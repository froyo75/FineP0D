from pathlib import Path
from dataclasses import dataclass
from datasets import load_dataset
from utils.helpers import list_dirs, create_dir, download_file, safe_path, load_json_config, save_file, delete_dir, purge_empty_dirs, delete_file
from utils.config import DATASET_DIR_PATH
from modules.resource_base import ResourceBase
from utils.logger import get_logger
from fastapi import UploadFile
from typing import Any

dataset_logger = get_logger("Dataset")
hf_dataset_files = {"dataset_dict.json", "dataset_info.json", "state.json"}

async def handle_dataset(name: str, action: str, from_hf : bool = False, file_content: Any = None):
    """Handle dataset actions"""
    data = None
    if action == "download":
        dataset = Dataset(name)
        success, message = await dataset.download(from_hf)
    elif action == "upload":
        dataset = Dataset(name)
        success, message = await dataset.upload(file_content, True)
    elif action == "delete":
        dataset = Dataset(name)
        success, message = await dataset.remove()
    elif action == "list":
        success, message, datasets = get_dataset_files(None)
        data = {"datasets": datasets}
    else:
        success = False
        message = f"Invalid action: {action}"
    
    if data is not None:
        return {"success": success, "message": message, "data": data}
    else:
        return {"success": success, "message": message}

def purge_empty_hf_folders(folder_path: Path) -> bool:
    """Purge empty HuggingFace dataset folders."""
    path = Path(folder_path)
    if not path.exists() or not path.is_dir():
        return False
    entries = list(path.iterdir())
    if not entries:
        return False
    for entry in entries:
        if entry.is_file():
            if entry.name not in hf_dataset_files:
                return False
        elif entry.is_dir():
            if not purge_empty_hf_folders(entry):
                return False
    # Folder contains only HF metadata - purge it
    for entry in list(path.iterdir()):
        if entry.is_file():
            delete_file(str(entry))
        elif entry.is_dir():
            delete_dir(str(entry), remove_root=True)
    return True

def get_dataset_files(search_item: str) -> tuple[bool, str, list]:
    """List datasets or files, or find a particular item if search_item is set."""
    try:
        files = []
        def is_hf_folder(folder_path):
            """Check if a folder contains any HuggingFace dataset files."""
            return any((folder_path / hf_file).exists() for hf_file in hf_dataset_files)

        def traverse_folder(folder_path, inherited_from_hf=False):
            current_from_hf = inherited_from_hf or is_hf_folder(folder_path)
            for path in folder_path.iterdir():
                if path.is_file():
                    filename = path.name
                    filesize = path.stat().st_size
                    relative_path = str(path.relative_to(DATASET_DIR_PATH))
                    if filename in hf_dataset_files:
                        continue
                    file_entry = {"path": relative_path, "from_hf": current_from_hf, "size": filesize}
                    files.append(file_entry)
                    if search_item is not None and relative_path == search_item:
                        return True, "Found search item", [file_entry]
                elif path.is_dir():
                    found, msg, data = traverse_folder(path, current_from_hf)
                    if found:
                        return found, msg, data
            return False, "Item not found", None if search_item else files

        result = traverse_folder(Path(DATASET_DIR_PATH))
        if search_item is not None:
            return result
        else:
            return True, "Listed successfully", files
    except Exception as e:
        dataset_logger.error(f"Error getting dataset files: {str(e)}")
        return False, f"Error getting dataset files", {}

class Dataset(ResourceBase):
    def __init__(self, dataset_name: str):
        super().__init__(dataset_name, DATASET_DIR_PATH)
        self.config = self.initialize_config()

    async def download(self, from_hf: bool) -> tuple[bool, str]:
        """Download a dataset from Hugging Face or URL"""
        try:
            safe_dataset_name, dataset_folder_name, dataset_folder_path = self.initialize_resource_path(True)
            if from_hf:
                # Download from Hugging Face
                dataset_logger.info(f"Downloading dataset from Hugging Face: {self.resource_name}")
                dataset = load_dataset(self.resource_name, token=self.config.get("hf_api_key", None))
                dataset.save_to_disk(dataset_folder_path)
                dataset_logger.info(f"Dataset downloaded successfully from HF: {dataset_folder_name}")
                return True, f"Dataset downloaded successfully from HF: {dataset_folder_name}"
            else:
                # Download from URL
                dataset_logger.info(f"Downloading dataset from URL: {self.resource_name}")
                target_path = dataset_folder_path / safe_dataset_name.name
                if await download_file(self.resource_name, target_path):
                    dataset_logger.info(f"Dataset downloaded successfully: {dataset_folder_name}")
                    return True, f"Dataset downloaded successfully: {dataset_folder_name}"
                else:
                    return False, f"Failed to download dataset from URL: {self.resource_name}"
        except Exception as e:
            dataset_logger.error(f"Error downloading dataset {self.resource_name}: {str(e)}")
            return False, f"Error downloading dataset: {self.resource_name}"

    async def upload(self, file_content: bytes | UploadFile, create_folder: bool) -> tuple[bool, str]:
        """Upload a new dataset from a file"""
        try:
            success = await super().upload(file_content, create_folder)
            if not success:
                dataset_logger.error(f"Failed to upload dataset: {self.resource_name}")
                return False, f"Failed to upload dataset"
            dataset_logger.info(f"Dataset uploaded successfully: {self.resource_name}")
            return True, f"Dataset uploaded successfully"
        except Exception as e:
            dataset_logger.error(f"Error uploading dataset: {str(e)}")
            return False, f"Error uploading dataset"

    async def remove(self) -> tuple[bool, str]:
        """Remove a dataset"""
        try:
            success = super().remove()
            if not success:
                dataset_logger.error(f"Failed to remove dataset: {self.resource_name}")
                return False, f"Failed to remove dataset"
            dataset_logger.info(f"Dataset removed successfully: {self.resource_name}")
            return True, f"Dataset removed successfully"
        except Exception as e:
            dataset_logger.error(f"Error removing dataset: {str(e)}")
            return False, f"Error removing dataset"
        finally:
            purge_empty_hf_folders(DATASET_DIR_PATH)
            purge_empty_dirs(DATASET_DIR_PATH, DATASET_DIR_PATH)