#!/usr/bin/env python3

"""
DocxScribe: convert.py (Batching Version)
=========================================
Uses a local LLM (Ollama) and LangChain to parse unstructured .docx
screenplays in "page-like" batches, converting them into clean .fdx format.

This method is context-aware, faster, and more accurate.
It is resumable, picking up from the last successfully processed chunk.
"""

import os
import sys
import json
import docx
import ollama
import xml.etree.ElementTree as ET

# LangChain & Pydantic Imports
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_ollama import ChatOllama
from pydantic import BaseModel, Field
from typing import List, Literal

# --- Configuration ---
INPUT_DOCX_FILE = "input/sample.docx"
OUTPUT_FDX_FILE = "output/generated_script.fdx"
OLLAMA_MODEL = "qwen3"
PROGRESS_FILE = "progress.txt"
#
# --- Batching & Chunking Config ---
# ~1500-2000 chars is a good "page-like" chunk.
# Llama3's 8k token window can handle this easily.
CHUNK_SIZE = 2000 
CHUNK_OVERLAP = 100
# --- End Configuration ---


# 1. --- Define Structured Output (Pydantic) ---

# This defines a single line of the script
class ScriptLine(BaseModel):
    type: Literal["Scene Heading", "Action", "Character", "Parenthetical", "Dialogue", "Other"] = Field(
        description="The classified type of the script element."
    )
    text: str = Field(description="The original, unmodified text of the line.")

# This defines the "page" or "batch" we expect back from the LLM
class ScriptPage(BaseModel):
    lines: List[ScriptLine] = Field(description="A list of all script lines from the provided text chunk.")


# 2. --- Text & XML Functions ---

def get_text_from_docx(filename):
    """
    Opens a .docx file and returns all paragraph text as a single string.
    Exits the script if the file is not found.
    """
    if not os.path.exists(filename):
        print(f"[ERROR] Input file not found: {filename}")
        sys.exit(1)
    
    try:
        doc = docx.Document(filename)
        all_text = []
        for para in doc.paragraphs:
            all_text.append(para.text)
        
        # Join all paragraphs with a single newline to preserve script structure
        full_script_text = "\n".join(all_text)
        print(f"[INFO] Read {len(all_text)} total paragraphs from {filename}.")
        return full_script_text
    except Exception as e:
        print(f"[ERROR] Failed to read .docx file: {e}")
        sys.exit(1)

def load_progress(filename):
    start_chunk_index = 0
    if os.path.exists(filename):
        try:
            with open(filename, 'r') as f:
                content = f.read().strip()
                if content:
                    start_chunk_index = int(content)
                    print(f"[INFO] Resuming from chunk {start_chunk_index}.")
        except Exception:
            start_chunk_index = 0
    return start_chunk_index

def save_progress(filename, index):
    try:
        with open(filename, 'w') as f:
            f.write(str(index))
    except Exception as e:
        print(f"[WARN] Failed to save progress to {filename}: {e}")

def load_or_create_xml_tree(filename):
    try:
        tree = ET.parse(filename)
        root = tree.getroot()
        content = root.find("Content")
        if content is None:
            content = ET.SubElement(root, "Content")
        print(f"[INFO] Loaded existing .fdx file: {filename}")
    except (FileNotFoundError, ET.ParseError):
        print(f"[INFO] Creating new .fdx file: {filename}")
        root = ET.Element("FinalDraft", {"DocumentType": "Script", "Version": "3"})
        content = ET.SubElement(root, "Content")
        tree = ET.ElementTree(root)
    return tree, content

def append_to_xml(content, classified_page: ScriptPage):
    """
    Appends a list of classified lines to the XML content tree.
    """
    for line in classified_page.lines:
        # Ignore "Other" or empty lines
        if line.type == "Other" or not line.text.strip():
            continue
            
        p_element = ET.SubElement(content, "Paragraph", {"Type": line.type})
        text_element = ET.SubElement(p_element, "Text")
        text_element.text = line.text


# 3. --- Main Function ---

def main():
    print("[INFO] Starting DocxScribe (Batching Mode)...")
    os.makedirs(os.path.dirname(OUTPUT_FDX_FILE), exist_ok=True)

    # 1. Setup LangChain model, parser, and prompt
    try:
        llm = ChatOllama(
            model=OLLAMA_MODEL,
            format="json",  # Force JSON output
            temperature=0   # Deterministic
        )
        print(f"[INFO] Connected to Ollama, using model: {OLLAMA_MODEL}")
    except Exception as e:
        print(f"[ERROR] Failed to connect to Ollama. Is it running?")
        print(f"Details: {e}")
        sys.exit(1)
        
    parser = PydanticOutputParser(pydantic_object=ScriptPage)

    prompt_template = """
    You are an expert screenplay formatting assistant. I will provide a chunk of a script.
    Your task is to analyze the entire chunk to understand its context (e.g., who is speaking, what is action) 
    and then return a JSON object containing a list of *every* line, classified correctly.
    
    The valid types are:
    - "Scene Heading" (e.g., INT. APARTMENT - NIGHT)
    - "Action" (e.g., He runs down the hall.)
    - "Character" (e.g., MARK)
    - "Parenthetical" (e.g., (whispering))
    - "Dialogue" (e.g., We have to go!)
    - "Other" (e.g., title pages, blank lines, or text you cannot classify)

    {format_instructions}

    Here is the script chunk:
    ---
    {script_chunk}
    ---
    """
    
    prompt = PromptTemplate(
        template=prompt_template,
        input_variables=["script_chunk"],
        partial_variables={"format_instructions": parser.get_format_instructions()}
    )
    
    # Create the processing chain
    chain = prompt | llm | parser

    # 2. Load docx and create chunks
    full_script_text = get_text_from_docx(INPUT_DOCX_FILE)
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""] # Split by newlines first
    )
    chunks = text_splitter.split_text(full_script_text)
    total_chunks = len(chunks)

    # 3. Load progress
    start_chunk_index = load_progress(PROGRESS_FILE)
    tree, content = load_or_create_xml_tree(OUTPUT_FDX_FILE)

    # 4. Main Processing Loop
    print(f"--- Starting conversion of {total_chunks} chunks ---")
    for i in range(start_chunk_index, total_chunks):
        chunk = chunks[i]
        
        print(f"[INFO] Processing chunk {i + 1} / {total_chunks}...")
        
        try:
            # (A) Call the LLM chain
            # .invoke() runs the full chain: prompt -> llm -> parser
            classified_page: ScriptPage = chain.invoke({"script_chunk": chunk})
            
            # (B) Build the XML
            append_to_xml(content, classified_page)
            
            # (C) Save progress (the *next* chunk to process)
            save_progress(PROGRESS_FILE, i + 1)
            
            # (D) Save the .fdx file periodically
            if i % 10 == 0 or i == total_chunks - 1: # Save every 10 chunks
                tree.write(OUTPUT_FDX_FILE, encoding="UTF-8", xml_declaration=True)

        except Exception as e:
            print(f"\n[!!! FATAL ERROR !!!]")
            print(f"Failed on chunk {i + 1}.")
            print(f"Details: {e}")
            print(f"[INFO] Saving partial work to {OUTPUT_FDX_FILE} and exiting.")
            tree.write(OUTPUT_FDX_FILE, encoding="UTF-8", xml_declaration=True)
            sys.exit(1)

    # 5. Final Save and Cleanup
    print("\n--- Conversion Complete ---")
    print(f"[SUCCESS] Successfully converted {total_chunks} chunks.")
    print(f"Output saved to: {OUTPUT_FDX_FILE}")
    
    if os.path.exists(PROGRESS_FILE):
        os.remove(PROGRESS_FILE)
        print("[INFO] Cleaned up progress file.")


if __name__ == "__main__":
    main()