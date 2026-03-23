import threading
from utils.helpers import save_yaml_config, load_yaml_config, load_json_config , save_json_config, safe_cmd, copy_file, str_to_bool, archive_dir
from utils.config import TUNE_DIR_PATH, TUNE_DATASET_PREPARED_DIR_NAME, MODEL_DIR_PATH, DATASET_DIR_PATH, GRADIO_ENABLED, GRADIO_PORT, GRADIO_BIND_ADDRESS, GRADIO_SHARE, GRADIO_ANALYTICS, FRAMEWORK_MAX_PROCESS, WANDB_ENABLED, WANDB_LOG_MODEL, WANDB_WATCH
from utils.logger import get_logger
from pathlib import Path
from modules.dataset import get_dataset_files
from modules.process import ManageProcess
from datetime import datetime
from modules.notify import notify
import uuid
import shlex
import atexit
import signal
import sys
import os

default_env = os.environ.copy()
state_filename = "axolotl_state.json"
log_filename = "axolotl.log"
do_not_track = 1
process_count = 0

axolotl_logger = get_logger("Axolotl")

class Axolotl:
    def __init__(self, mode: str, hf_api_key: str = None, wandb_entity: str = None, wandb_api_key: str = None, dataset_name: str = None, lora: bool = None, output_folder: str = None, config_path: str = None, options: str = None):
        self.mode = mode
        self.wandb_entity = wandb_entity
        self.wandb_api_key = wandb_api_key
        self.hf_api_key = hf_api_key
        self.dataset_name = dataset_name
        self.output_folder = output_folder
        self.config_path = config_path
        self.lora = lora
        self.state_path = self._get_state_path()
        self.options = options
        self.process = None

    def _build_config(self) -> bool:
        """Build the configuration"""
        current_config = load_yaml_config(self.config_path)
        if current_config is None:
            return False
        else:
            if self.mode == "resume":
              return True
            new_config = current_config.copy()
            if self.mode == "inference" and str_to_bool(GRADIO_ENABLED) is True:
                new_config["gradio_title"] = str(Path(self.output_folder).name)
                new_config["gradio_share"] = str_to_bool(GRADIO_SHARE)
                new_config["gradio_server_name"] = GRADIO_BIND_ADDRESS
                new_config["gradio_server_port"] = int(GRADIO_PORT)
            elif self.mode == "tune":
                new_config["output_dir"] = str(Path(self.output_folder).resolve())
                if self.dataset_name is not None and self.dataset_name != "":
                    selected_dataset = self.dataset_name
                    new_config["datasets"][0]["path"] = str(Path(f"{DATASET_DIR_PATH}/{selected_dataset}").resolve())
                else:
                    selected_dataset = new_config["datasets"][0]["path"]
                success, message, dataset = get_dataset_files(selected_dataset)
                if not success or dataset is None:
                    axolotl_logger.error(f"Dataset not found: {selected_dataset}")
                    return False
                new_config["dataset_prepared_path"] = str(Path(f"{self.output_folder}/{TUNE_DATASET_PREPARED_DIR_NAME}").resolve())
                if str_to_bool(WANDB_ENABLED) is True:
                    new_config["use_wandb"] = str_to_bool("true")
                    new_config["wandb_entity"] = self.wandb_entity
                    new_config["wandb_project"] = str(Path(self.config_path).stem)
                    new_config["wandb_name"] = f"{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:8]}"
                    new_config["wandb_watch"] = WANDB_WATCH
                    new_config["wandb_log_model"] = WANDB_LOG_MODEL
            elif self.mode == "evaluate":
                    new_config["use_wandb"] = str_to_bool("false")
            if save_yaml_config(self.config_path, new_config):
                axolotl_logger.info(f"Config saved to {self.config_path}")
            else:
                axolotl_logger.error(f"Failed to save config to {self.config_path}")
                return False
        return True
    
    def _build_state(self, status: str = "unknown") -> bool:
        """Build the state file"""
        if self.mode == "inference" or self.mode == "evaluate":
            config_name = f"{self.output_folder}/{Path(self.config_path).name}"
        else:
            config_name = self.config_path
        state = {
            "mode": self.mode,
            "output_folder": self.output_folder,
            "config_name": config_name,
            "options": self.options,
            "status": status,
            "pid": self.process.proc.pid,
            "datetime": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }            
        if not save_json_config(self.state_path, state):
            return False
        return True

    def _build_env(self) -> dict:
        """Build the environment"""
        env = default_env.copy()
        if self.wandb_api_key and str_to_bool(WANDB_ENABLED) is True:
            env["WANDB_API_KEY"] = self.wandb_api_key
        if self.hf_api_key:
            env["HF_TOKEN"] = self.hf_api_key
        if self.mode == "evaluate":
            env["WANDB_MODE"] = "disabled"
        env["AXOLOTL_DO_NOT_TRACK"] = str(do_not_track)
        env["GRADIO_ANALYTICS_ENABLED"] = GRADIO_ANALYTICS
        return env

    def _build_command(self) -> list:
        """Build the command"""
        cmd = []
        base_tune = f"axolotl preprocess {self.config_path} && axolotl train {self.config_path} && axolotl merge-lora {self.config_path}"
        base_resume = f"axolotl train {self.config_path} && axolotl merge-lora {self.config_path}"
        base_inference = f"axolotl inference {self.config_path}"
        base_evaluate = f"axolotl evaluate {self.config_path}"
        base_options = " " + " ".join(shlex.quote(part) for part in shlex.split(self.options)) if self.options else ""
        if self.mode == "tune":
            base_cmd = base_tune
            if self.options:
                base_cmd += base_options
            cmd = ["bash", "-c", base_cmd]
        elif self.mode == "resume":
            base_cmd = base_resume
            last_checkpoint = self._get_last_checkpoint()
            if last_checkpoint is not None:
                base_cmd += f" --resume-from-checkpoint {last_checkpoint}"
            else:
                base_cmd += f" --resume-from-checkpoint {self.output_folder}"
            if self.options:
                base_cmd += base_options
            cmd = ["bash", "-c", base_cmd]
        elif self.mode == "inference":
            base_cmd = base_inference
            if str_to_bool(GRADIO_ENABLED) is True:
              base_cmd += f" --gradio"
            if self.lora:
              base_cmd += f" --lora-model-dir={shlex.quote(self.output_folder)}"
            else:
              base_model_dir = f"{self.output_folder}/merged"
              base_cmd += f" --base-model={shlex.quote(base_model_dir)}"
            cmd = ["bash", "-c", base_cmd]
        elif self.mode == "evaluate":
            base_cmd = base_evaluate
            if self.options:
                base_cmd += base_options
            cmd = ["bash", "-c", base_cmd]
        else:
            return None
        return cmd

    def _watchdog(self) -> bool:
        """Watchdog for the process"""
        global process_count
        exit_code = self.process.proc.wait()
        if exit_code == 0:
            self._build_state("finished")
            axolotl_logger.info(f"Process finished")
            notify(self.mode, f"{self.mode} finished successfully", "success")
            copy_modes = ["tune", "resume"]
            if self.mode in copy_modes:
                if copy_file(self.state_path, self.output_folder):
                    axolotl_logger.info(f"Saved state file to {self.output_folder}")
                else:
                    axolotl_logger.error(f"Failed to save state file to {self.output_folder}")
                if copy_file(self.config_path, self.output_folder):
                    axolotl_logger.info(f"Saved config file to {self.output_folder}")
                else:
                    axolotl_logger.error(f"Failed to save config file to {self.output_folder}")
                if self._archive_model():
                    axolotl_logger.info(f"Full model available at {self.output_folder}")
                    model_folder_name = Path(self.output_folder).name
                    notify(self.mode, f"Full model available at {model_folder_name}", "success")
        else:
            axolotl_logger.info(f"Process exited with code {exit_code} (may have been killed)")
            if exit_code < 0 or exit_code == 1:
                notify(self.mode, f"{self.mode} stopped (may have been killed)", "error")
                self._build_state("stopped")
            else:
                notify(self.mode, f"{self.mode} exited with code {exit_code}", "error")
                self._build_state("error")
        process_count -= 1
    
    def _cleanup(self):
        """Update the state file if the main process exits while the process is running"""
        if self.state_path is None:
            return
        current_state = load_json_config(self.state_path)
        if current_state and current_state.get("status") == "running":
            self._build_state("killed")
            axolotl_logger.warning("Main process exited while process was running — state set to stopped")

    def _get_state_path(self) -> str:
        """Get the state path"""
        if self.mode == "tune" or self.mode == "resume":
            return f"{TUNE_DIR_PATH}/{state_filename}"
        else:
            return f"{self.output_folder}/{state_filename}"

    def _get_last_checkpoint(self) -> str:
        """Get the last checkpoint"""
        checkpoints = [int(d.name.split("-")[1]) for d in Path(self.output_folder).glob("checkpoint-*")]
        if len(checkpoints) == 0:
            return None
        else:
            latest = max(checkpoints)
            checkpoint_path = Path(self.output_folder) / f"checkpoint-{latest}"
            return checkpoint_path

    def _archive_model(self) -> bool:
        """Archive the model"""
        source_dir = f"{self.output_folder}/merged"
        archive_folder_name = Path(self.output_folder).name
        current_state_path = f"{self.output_folder}/{state_filename}"
        current_config_path = f"{self.output_folder}/{Path(self.config_path).name}"
        extra_files = [current_state_path, current_config_path]
        if not archive_dir(source_dir, archive_folder_name, extra_files):
            axolotl_logger.error(f"Failed to archive model: {source_dir} to {archive_folder_name}")
            return False
        axolotl_logger.info(f"Model archived successfully: {archive_folder_name}")
        return True

    def start(self, load_state: bool) -> bool:
        """Start axolotl"""
        global process_count
        if process_count >= int(FRAMEWORK_MAX_PROCESS):
            axolotl_logger.error(f"Max process count reached: {FRAMEWORK_MAX_PROCESS}")
            notify(self.mode, f"Max process count reached: {FRAMEWORK_MAX_PROCESS}", "error")
            return False
        if load_state:
            current_state = load_json_config(self.state_path)
            valid_state = ["stopped", "finished", "killed"]
            if current_state is None or current_state.get("status") not in valid_state:
                axolotl_logger.error(f"Failed to start {self.mode} @ {self.output_folder}")
                return False
            self.output_folder = current_state.get("output_folder")
            self.config_path = current_state.get("config_name")
            if self.options is None or self.options.strip() == "":
                self.options = current_state.get("options")
        if not self._build_config():
            axolotl_logger.error(f"Failed to build config for {self.mode} with {self.config_path} @ {self.output_folder}")
            return False
        command = self._build_command()
        env = self._build_env()
        self.process = ManageProcess(env, command, log_filename)
        if not self.process.start():
            return False
        self._build_state("running")
        threading.Thread(target=self._watchdog, daemon=True).start()
        atexit.register(self._cleanup)
        signal.signal(signal.SIGTERM, lambda s, f: sys.exit(0))
        signal.signal(signal.SIGINT, lambda s, f: sys.exit(0))
        axolotl_logger.info(f"{self.mode} started with {self.config_path} @ {self.output_folder}")
        process_count += 1
        return True

    def stop(self) -> bool:
        """Stop axolotl"""
        current_state = load_json_config(self.state_path)
        if not current_state or not current_state.get("pid") or current_state.get("status") != "running":
            return False
        proc_pid = current_state["pid"]
        process = ManageProcess(None, None, log_filename)
        stopped = process.stop(proc_pid)
        if not stopped:
            axolotl_logger.error(f"Failed to stop {self.mode}")
            return False
        axolotl_logger.info(f"Stopped {self.mode}")
        return True

    def status(self) -> tuple[str, str]:
        """Get the current status"""
        current_state = load_json_config(self.state_path)
        if current_state is None:
            return "unknown", None
        else:
            config_path = current_state.get("config_name")
            config_filename = Path(config_path).name
            return current_state.get("status"), config_filename
