from pathlib import Path
from utils.helpers import safe_path, create_dir, delete_dir, delete_file, save_file, save_upload_file, list_dirs, load_json_config
from utils.config import CONFIG_FILE_PATH
from utils.logger import get_logger
from fastapi import UploadFile

resource_base_logger = get_logger("ResourceBase")

class ResourceBase:
    def __init__(self, resource_name: str, resource_dir_path: str):
        self.resource_name = resource_name
        self.resource_dir_path = resource_dir_path
        self.config = None

    def initialize_config(self) -> dict:
        """Initialize the config"""
        config_data = load_json_config(CONFIG_FILE_PATH)
        return config_data or {}

    def initialize_resource_path(self, create_folder: bool) -> tuple[Path, str, Path]:
        """Initialize the resource path"""
        safe_resource_name = safe_path(self.resource_dir_path, self.resource_name)
        if safe_resource_name:
            resource_base_path = Path(self.resource_dir_path)
            resource_folder_name = safe_resource_name.stem
            resource_folder_path = resource_base_path / resource_folder_name
            if create_folder and not create_dir(str(resource_folder_path)):
                resource_base_logger.error(f"Failed to create directory: {resource_folder_path}")
                raise Exception(f"Failed to create directory: {resource_folder_path}")
        else:
            resource_base_logger.error(f"Invalid resource name: {self.resource_name}")
            raise Exception(f"Invalid resource name: {self.resource_name}")
        return safe_resource_name, resource_folder_name, resource_folder_path

    async def upload(self, file_content: bytes | UploadFile, create_folder: bool) -> tuple[bool, str]:
        """Upload a resource"""
        try:
            safe_name, folder_name, folder_path = self.initialize_resource_path(create_folder)
            if create_folder:
                target_path = folder_path / safe_name.name
            else:
                target_path = safe_name

            is_upload_like = (
                not isinstance(file_content, (bytes, bytearray, memoryview))
                and hasattr(file_content, "read")
                and callable(getattr(file_content, "read", None))
            )

            if is_upload_like:
                success = await save_upload_file(str(target_path), file_content)
            else:
                success = await save_file(str(target_path), file_content)

            if success:
                return True, f"Uploaded successfully: {safe_name.name}"
            return False, f"Failed to save file: {self.resource_name}"
        except Exception as e:
            resource_base_logger.error(f"Error uploading {self.resource_name}: {str(e)}")
            return False, f"Error uploading resource: {self.resource_name}"

    def remove(self) -> tuple[bool, str]:
        """Remove a resource"""
        try:
            safe_name, folder_name, folder_path = self.initialize_resource_path(False)
            if safe_name.is_file():
                if delete_file(str(safe_name)):
                    return True, f"Removed file successfully: {safe_name.name}"
                else:
                    return False, f"Failed to remove file: {self.resource_name}"
            elif safe_name.is_dir() or (folder_name == self.resource_name):
                if delete_dir(folder_path, True):
                    return True, f"Removed directory successfully: {folder_name}"
                else:
                    return False, f"Failed to remove directory: {self.resource_name}"
            else:
                return False, f"Resource not found: {self.resource_name}"
        except Exception as e:
            resource_base_logger.error(f"Error removing {self.resource_name}: {str(e)}")
            return False, f"Error removing resource: {self.resource_name}"

