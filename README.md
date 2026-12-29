# Image Size Sorter v1.1

## Run locally
1. Install Python 3.10 or newer.
2. Open this folder in VS Code.
3. In the terminal, run:
   `py -m pip install -r requirements.txt`
4. Start the app:
   `py -m streamlit run app.py`
5. Open `http://localhost:8501`.

## Upload limit
The included `.streamlit/config.toml` sets Streamlit's maximum upload size to **1024 MB (1 GB) per file**. Restart Streamlit after changing this setting.

Large archives need enough available RAM and disk space. The app currently reads image data into memory while sorting, so a 1 GB ZIP may require substantially more than 1 GB of free memory. For very large batches, use smaller ZIP files if processing becomes slow or runs out of memory.


Output structure: each exact-dimension folder contains `JPG` and `PNG` subfolders. JPG/JPEG images go into `JPG`, PNG images go into `PNG`. Other supported image formats remain directly in the dimension folder.
\nVersion 1.3 adds optional filename renaming. Select a Brand, Level and SKU/Code to create filenames in the format `brand_level_code_widthxheight_index.extension`. Region Name and Prod ID are reference fields.\n
Version 1.4 adds upload options for ZIP files, multiple individual images, and entire folders (directory upload).

Version 1.4.1: Fixed uploader compatibility. The folder option now uses multi-file selection; open a folder and press Ctrl+A to select images. For nested folder structures, ZIP upload preserves full paths.

Version 1.4.2: Native folder upload is enabled. Streamlit 1.49.0 or newer is required. Run `py -m pip install -r requirements.txt --upgrade` after replacing the app.

Version 1.4.3 fixes folder selection by using a local Windows folder picker (tkinter) instead of passing the unsupported string 'directory' to Streamlit's accept_multiple_files parameter. This browse-folder option is intended for local use on the same computer running Streamlit.

Version 1.4.4: Folder dialog now runs in a separate Python process to avoid Tkinter async/thread cleanup errors in Streamlit. This stabilizes local folder selection and subsequent Scan & Sort actions.
\nVersion 1.5 adds batch processing: scan folders/images one at a time, accumulate them in the current session, and download all batches in one ZIP. Each source folder is retained as a top-level folder in the output archive. Use Clear batch and start again to reset.\n
Version 1.5.1 fixes the missing batch download area. After adding images, the Batch results section displays the single Download all folders together (ZIP) button and a Clear batch button.

Version 1.5.2 changes batch output layout: all images from every scanned folder are combined into shared exact-dimension folders, not separated by source folder. Each dimension folder contains JPG and PNG subfolders. Source folder information remains in the CSV report.

Version 1.5.3 fixes batch renaming: each image stores the Brand, Level, SKU/Code and Index settings active when its folder was scanned. Final ZIP generation uses those per-scan settings rather than the last form values. Filenames now include simplified aspect ratio after pixel dimensions (e.g. `bb_sku_H8W901_1200x1200_1x1_0.jpg`). Indexes increment for images sharing the same naming configuration and dimensions, avoiding duplicate suffixes like `_2_1`.

Version 1.5.4 fixes index sequencing by maintaining separate counters for JPG/JPEG and PNG files. Each format starts its own index sequence (0, 1, 2...) for the same brand/level/code/dimensions. It also sorts images deterministically before assigning indexes so numbering is stable between runs.
