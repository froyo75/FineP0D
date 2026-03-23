import shutil
from urllib.parse import unquote, urlparse
from utils.logger import get_logger
from pathlib import Path
import httpx
import aiofiles
import json
import yaml
import tarfile
import os
from fastapi import UploadFile

helpers_logger = get_logger("Helpers")

def safe_path(base_dir: str, path: str) -> Path:
    """Handle Safe path"""
    base = Path(base_dir).resolve()
    decoded_input = unquote(path)
    normalized_input = decoded_input.replace("\\", "/")
    target = (base / normalized_input).resolve()
    if base != target and base not in target.parents:
        helpers_logger.error(f"Invalid path: {path}")
        return None
    return target

def safe_cmd(cmd: str) -> str:
    """Handle Safe command"""
    disallowed_operators = ['&&', '||', ';', '|', '`', '$(', ')', '<', '>', '>>', '2>', '&', '\n', '\\', '"', "'"]
    for op in disallowed_operators:
        if op in cmd:
            helpers_logger.error(f"Unsafe command input: detected disallowed operator '{op}' in '{cmd}'")
            return None
    return cmd

def safe_archive(archive_path: str, destination: str) -> bool:
    """Handle Safe archive"""
    try:
        dest_path = Path(destination).resolve()
        with tarfile.open(archive_path, "r:gz") as tar:
            for m in tar.getmembers():
                member_path = (dest_path / m.name).resolve()
                # Check for path traversal
                if member_path != dest_path and dest_path not in member_path.parents:
                    helpers_logger.error(f"Path traversal detected:: {m.name}")
                    return False
                # Check dangerous tar entry types
                if m.issym() or m.islnk() or m.isdev() or m.isfifo():
                    helpers_logger.error(f"Dangerous tar entry type detected: {m.name}")
                    return False
            return True
    except Exception as e:
        helpers_logger.error(f"Unsafe archive: {archive_path}: {e}.")
        return False

def create_dir(directory: str) -> bool:
    """Create a directory"""
    path = Path(directory)
    if not path.exists():
        try:
            helpers_logger.info(f"Creating directory {directory}")
            path.mkdir(parents=True, exist_ok=True)
            return True
        except Exception as e:
            helpers_logger.error(f"Error creating directory {directory}: {e}.")
            return False
    return True

def delete_dir(directory: str, remove_root: bool = False) -> bool:
    """Delete entire directory or subfolders only"""
    path = Path(directory)
    if not path.exists():
        helpers_logger.error(f"Directory not found: {directory}")
        return False
    try:
        helpers_logger.info(f"Deleting directory {directory}")
        if remove_root:
            shutil.rmtree(path)
        else:
            for entry in path.iterdir():
                if entry.is_dir():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
        return True
    except Exception as e:
        helpers_logger.error(f"Error deleting directory {directory}: {e}.")
        return False

def get_dir_size(directory: str) -> int:
    """Get the total size of a directory"""
    path = Path(directory)
    if not path.exists() or not path.is_dir():
        helpers_logger.error(f"Directory not found: {directory}")
        return 0
    total_size = 0
    for file in path.glob("**/*"):
        if file.is_file():
            try:
                total_size += file.stat().st_size
            except OSError:
                continue
    return total_size

def purge_empty_dirs(directory: str, root_directory: str) -> bool:
    """Purge empty directories"""
    path = Path(directory)
    if not path.exists():
        helpers_logger.error(f"Directory not found: {directory}")
        return False
    try:
        root_path = Path(root_directory).resolve()
        for entry in list(path.iterdir()):
            if entry.is_dir():
                purge_empty_dirs(entry, root_directory)
        if not any(path.iterdir()):
            if path.resolve() == root_path:
                return True
            helpers_logger.info(f"Deleting empty directory {directory}")
            delete_dir(str(path), remove_root=True)
        return True
    except Exception as e:
        helpers_logger.error(f"Error purging empty directories {directory}: {e}.")
        return False
        
def delete_file(file_path: str) -> bool:
    """Delete a file"""
    path = Path(file_path)
    if not path.exists():
        helpers_logger.error(f"File not found: {file_path}")
        return False
    try:
        helpers_logger.info(f"Deleting file {file_path}")
        path.unlink()
        return True
    except Exception as e:
        helpers_logger.error(f"Error deleting file {file_path}: {e}.")
        return False

def copy_file(source: str, destination: str) -> bool:
    """Copy a file"""
    source_path = Path(source)
    destination_path = Path(destination)
    if not source_path.exists() or not destination_path.exists():
        helpers_logger.error(f"Source or destination not found: {source} or {destination}")
        return False
    try:
        shutil.copy(source, destination)
        return True
    except Exception as e:
        helpers_logger.error(f"Error copying file {source} to {destination}: {e}.")
        return False

def list_dirs(directory: str) -> list:
    """List directories"""
    path = Path(directory)
    return [item.name for item in path.iterdir() if item.is_dir()]

def str_to_bool(value: str) -> bool:
    """Convert a string to a boolean"""
    if value.lower() == "true":
        return True
    elif value.lower() == "false":
        return False
    else:
        helpers_logger.error(f"Cannot convert {value} to a boolean.")
        return False

async def download_file(url: str, destination: str) -> bool:
    """Download a file from a URL"""
    try:
        async with httpx.AsyncClient(follow_redirects=True) as client:
            helpers_logger.info(f"Downloading file from {url} to {destination}...")
            response = await client.get(url)
            response.raise_for_status()
            async with aiofiles.open(destination, "wb") as f:
                await f.write(response.content)
        return True
    except Exception as e:
        helpers_logger.error(f"Error downloading file from {url}: {e}.")
        return False

async def save_file(file_path: str, file_content: bytes) -> bool:
    """Save a file"""
    try:
        helpers_logger.info(f"Saving file to {file_path}...")
        async with aiofiles.open(file_path, "wb") as f:
            await f.write(file_content)
        return True
    except Exception as e:
        helpers_logger.error(f"Error saving file {file_path}: {e}.")
        return False

async def save_upload_file(file_path: str, upload_file: UploadFile, chunk_size: int = 1024 * 1024) -> bool:
    """Save an UploadFile to disk in chunks."""
    try:
        helpers_logger.info(f"Saving upload to {file_path} (chunked)...")
        async with aiofiles.open(file_path, "wb") as f:
            while True:
                chunk = await upload_file.read(chunk_size)
                if not chunk:
                    break
                await f.write(chunk)
        return True
    except Exception as e:
        helpers_logger.error(f"Error saving upload file {file_path}: {e}.")
        return False

def load_json_config(config_file: str) -> dict:
    """Load a configuration file"""
    path = Path(config_file)
    if not path.exists():
        helpers_logger.error(f"File not found: {config_file}")
        return None
    try:
        with open(config_file, "r", encoding='utf-8') as file:
            file.seek(0)
            return json.load(file)
    except Exception as e:
        helpers_logger.error(f"Error loading config file {config_file}: {e}.")
        return None

def save_json_config(config_file: str, config_data: dict) -> bool:
    """Save a configuration file"""
    try:
        with open(config_file, "w", encoding='utf-8') as file:
            json.dump(config_data, file, indent=4)
        return True
    except Exception as e:
        helpers_logger.error(f"Error saving config file {config_file}: {e}.")
        return False
    
def load_yaml_config(config_file: str) -> dict:
    """Load a configuration file"""
    path = Path(config_file)
    if not path.exists():
        helpers_logger.error(f"File not found: {config_file}")
        return None
    try:
        with open(config_file, "r", encoding='utf-8') as file:
            return yaml.load(file, Loader=yaml.FullLoader)
    except Exception as e:
        helpers_logger.error(f"Error loading config file {config_file}: {e}.")
        return None

def save_yaml_config(config_file: str, config_data: dict) -> bool:
    """Save a configuration file"""
    path = Path(config_file)
    if not path.exists():
        helpers_logger.error(f"File not found: {config_file}")
        return False
    try:
        with open(config_file, "w", encoding='utf-8') as file:
            yaml.dump(config_data, file, default_flow_style=False)
        return True
    except Exception as e:
        helpers_logger.error(f"Error saving config file {config_file}: {e}.")
        return False

def archive_dir(directory: str, archive_name: str, extra_files: list[str] = None) -> bool:
    """Archive a directory to a tar.gz file"""
    path = Path(directory)
    if not path.exists() or not path.is_dir():
        helpers_logger.error(f"Directory not found: {directory}")
        return False
    try:
        output_path = f"{path.parent}/{archive_name}.tar.gz"
        if Path(output_path).exists():
            helpers_logger.error(f"Archive already exists: {output_path}")
            return False
        valid_extra_files = []
        if extra_files:
            for extra_file in extra_files:
                extra_path = Path(extra_file)
                if not extra_path.exists() or not extra_path.is_file():
                    helpers_logger.error(f"Extra file not found: {extra_file}")
                    return False
                valid_extra_files.append(extra_path)
        helpers_logger.info(f"Archiving {directory} to {output_path}")
        with tarfile.open(output_path, "w:gz") as tar:
            tar.add(str(path), arcname=path.name)
            for extra_path in valid_extra_files:
                tar.add(str(extra_path), arcname=extra_path.name)
        return True
    except Exception as e:
        helpers_logger.error(f"Error archiving directory {directory}: {e}.")
        return False

def unarchive_file(archive_path: str, destination: str) -> bool:
    """Unarchive a file"""
    file_path = Path(archive_path)    
    if not file_path.exists():
        helpers_logger.error(f"File not found: {archive_path}")
        return False
    try:
        if not create_dir(destination):
            helpers_logger.error(f"Error creating directory: {destination}")
            return False
        if not archive_path.endswith(".tar.gz"):
            helpers_logger.error(f"Invalid archive type: {archive_path}")
            return False
        if not safe_archive(archive_path, destination):
            return False
        with tarfile.open(archive_path, "r:gz") as tar:
            tar.extractall(destination)
        return True
    except Exception as e:
        helpers_logger.error(f"Error unarchiving file {archive_path}: {e}.")
        return False