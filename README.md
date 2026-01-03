# UI Asset Converter for Alchemy Factory

A utility designed to convert Unreal Engine UI asset files (`.uasset`) for the game Alchemy Factory into standard PNG
images, preserving transparency information (Alpha channel). This allows the usage of the extracted images can be used
on game-related wikis or in other scripts/utilities (such as various recipe calculators, etc.)


## Initial Setup

### Prerequisites

Before starting, ensure you have the following prerequisites and follow the installation steps.

- **Python 3.x**: Ensure you have Python 3 installed on your system.
- **Pip**: The Python package installer should be available (usually is included with Python 3.x).

### Installation steps

#### 1. Clone or download this repository to your local machine

#### 2. Navigate to Your Project Directory

```bash
cd path/to/where/the/project/was/cloned
```

#### 3. Create the Virtual Environment

```bash
python3 -m venv .venv
# or on some Windows systems:
python -m venv .venv
```

This command creates a directory named .venv containing a copy of the Python interpreter and various supporting files.

#### 4. Activate the Virtual Environment

Before installing packages, you must activate the environment. The activation command is slightly different depending
on your operating system.

* macOS / Linux:
    ```bash
    source .venv/bin/activate
    ```

* Windows (Command Prompt):
    ```bash
    .venv\Scripts\activate.bat
    ```

* Windows (PowerShell):
    ```powershell
    .venv\Scripts\Activate.ps1
    ```

Once activated, your terminal prompt will usually change to show the name of the active environment
(e.g., `(.venv) ... $`).

#### 5. Install Packages

With the environment active, use pip to install any required packages.
They will be installed locally in the environment's directory, not globally on your system.

```bash
pip install -r requirements.txt
```


## Basic Usage

Once the setup is complete, you can run the converter using the `converter.py` script. The tool provides several options
to customize the conversion process.

NOTE: The textures (`.uasset` files from the game's data) must be extracted from the game's pak files before running
the converter using third party extraction tools such as [FModel](https://fmodel.app/). Some textures also require
the presence of a sidecar file with bulk data (`.ubulk`) in the same directory.

### Running the Script

The simplest way to run the tool is to execute it in the directory containing your `.uasset` files:

```bash
python uasset-converter.py
```

Make sure to specify the full path to the script if it is not in the same directory as your asset files.
It is generally recommended to run the script from the installation directory
and specify the input and output paths using one of the commands below.

### Common Commands

- **Specify Input and Output Directories**:
    ```bash
    python uasset-converter.py -i ./input_assets -o ./output_images
    ```

    If the output directory does not exist, it will be created automatically (along with any necessary parent
    directories). If the output path is not specified, it will be the same as the input path.

    The output directory is not cleared before conversion, but files may be overwritten if their names (and extension)
    match the ones that are being output as the result of the conversion.

- **Recursive Processing**:

    To process all `.uasset` files in a directory and its subdirectories:
    ```bash
    python uasset-converter.py -r
    ```

    When outputting, the input directory structure will be replicated in the output directory.

- **Erase Transparent Pixels**:

    To remove color data from pixels that are completely transparent during conversion
    (this makes output files slightly smaller):

    ```bash
    python uasset-converter.py --erase-transparent
    ```

- **View All Options**:

    To see a full list of available command-line arguments and their descriptions:
    ```bash
    python uasset-converter.py --help
    ```
