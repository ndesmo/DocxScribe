Here's a fun, engaging `README.md` for your **DocxScribe** repo. Just copy and paste this into your `README.md` file.

-----

# DocxScribe 🤖✨

> Your personal AI script doctor. Turns that messy `.docx` screenplay into a pristine `.fdx` file, all 100% locally.

We've all been there. You just finished your 110-page masterpiece. You're a writer, not a... well, you know... *formatter*. It's in a single, unstructured `.docx` file, and now you want to import it into Trellby, Final Draft, or Fade In.

You copy-paste it and... it looks like a bomb went off. 💣

Scene headings are action, characters are dialogue, and all your witty parentheticals are just sad, regular text.

**DocxScribe fixes this.** It reads your script, page by page, and uses a local Large Language Model (via Ollama) to figure out *what's what*. It understands the context, classifies every single line, and rebuilds your script as a perfectly structured `.fdx` file that your writing app will love.

-----

## 🔥 Features

  * 🧠 **Context-Aware:** It doesn't just look at one line at a time. It uses LangChain to send "page-like" chunks to the LLM, so it knows "MARK" (after some action) is a **Character** cue, not just a random name.
  * 🔒 **100% Local & Private:** Your script *never* leaves your computer. It's processed entirely by your local Ollama instance. No cloud, no fees, no privacy fears.
  * ⚡ **Fast (on a good GPU):** Batch processing is *way* faster than calling an API 5,000 times (once for every line).
  * 💥 **Fault-Tolerant:** If your 300-page epic fails on chunk 42 (page 84), don't sweat it. Just run the script again. It saves your progress and picks up right where it left off.
  * ✨ **Deterministic:** By default, it runs with `temperature=0`, meaning if you run it on the same file 100 times, you'll get the *exact* same `.fdx` file 100 times.

-----

## 🚀 Get it Running in 5 Minutes

### 1\. The Obvious Stuff

First, get this code.

```bash
git clone https://github.com/[YourUsername]/DocxScribe.git
cd DocxScribe
```

### 2\. Set Up Your Lair (The Virtual Environment)

It's just good practice.

```bash
# Create the venv
python -m venv venv

# Activate it
# On Windows (PowerShell)
.\venv\Scripts\Activate
# On macOS/Linux
source venv/bin/activate

# Install the magic
pip install -r requirements.txt
```

### 3\. Wake Up the AI (Start Ollama)

This script is just a "client." It needs to talk to the Ollama "server."

Make sure your **Ollama Desktop App** is running, or run this in a separate terminal:

```bash
ollama serve
```

### 4\. Get Your Model

The script is pre-configured for `qwen3`, but you can use any good instruction-tuned model. If you don't have it, get it:

```bash
ollama pull qwen3
```

*(Pro-tip: `llama3`, `gemma2`, and `phi3:medium` also work great\!)*

### 5\. Add Your Script

Drop your masterpiece (e.g., `MyAwesomeScript.docx`) into the `/input/` folder.

*(A `sample.docx` is already in there for you to test with\!)*

### 6\. RUN THE SCRIPT\!

Just... run it.

```bash
python convert.py
```

You'll see it connect to Ollama, find your file, and start processing it in chunks.

### 7\. Victory

Find your shiny new `generated_script.fdx` inside the `/output/` folder. Open Trellby or Final Draft, go to **File \> Import**, and enjoy your perfectly formatted script.

-----

## 🔧 How It Works (For the Nerds)

1.  **Read (`python-docx`):** Grabs all the text from your `.docx` file and joins it into one massive string.
2.  **Chunk (`LangChain`):** Uses `RecursiveCharacterTextSplitter` to intelligently slice that string into overlapping, "page-like" chunks.
3.  **Classify (`Ollama` + `Pydantic`):**
      * For each chunk, it sends a detailed prompt to your local LLM.
      * It *forces* the LLM to return a perfectly structured JSON object using Pydantic models (so it can't mess up).
4.  **Build (`xml.etree`):** It loops through the list of classified lines from the JSON and builds a valid Final Draft XML (`.fdx`) file, piece by piece.
5.  **Checkpoint:** After *every* successful chunk, it saves its progress to `progress.txt`. If it fails, it knows exactly where to restart.

-----

## ⚙️ Configuration

Want to use `llama3` instead of `qwen3`? Or change the chunk size?

Easy. Just open `convert.py` and edit the configuration variables at the top.

```python
# --- Configuration ---
INPUT_DOCX_FILE = "input/sample.docx" 
OUTPUT_FDX_FILE = "output/generated_script.fdx" 
OLLAMA_MODEL = "qwen3"  # <-- CHANGE THIS
PROGRESS_FILE = "progress.txt"
#
# --- Batching & Chunking Config ---
CHUNK_SIZE = 2000 # <-- TWEAK THESE
CHUNK_OVERLAP = 100
# --- End Configuration ---
```

-----

## 📜 License

This is under the **MIT License**. Go nuts. If you build a billion-dollar company with this, maybe buy me a coffee or something.