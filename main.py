import modules.server as server
from utils.load import init_load
from utils.config import LOG_DIR_PATH, LOG_FILENAME, LOG_LEVEL, HOST, PORT
from utils.logger import setup_logging
import uvicorn

init_load()
main_logger = setup_logging(f"{LOG_DIR_PATH}/{LOG_FILENAME}", LOG_LEVEL)

def main():
    """
    Main entry point for FineP0D.
    """
    try:
        main_logger.info("Starting the application...")
        uvicorn.run(server.app, host=HOST, port=int(PORT))
    except Exception as e:
        main_logger.error(f"Error starting the application: {e}")

if __name__ == "__main__":
    main()