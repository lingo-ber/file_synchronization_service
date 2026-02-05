import logging
import os


def init_logging_config(log_file_path: str) -> None:
    """Инициализирует конфигурацию логирования для приложения.

    Создаёт папку по пути файла, если её ещё нет.
    Настраивает базовую конфигурацию модуля logging для записи логов в указанный файл.
    Использует уровень INFO для фильтрации сообщений.

    Args:
        log_file_path: Абсолютный или относительный путь к файлу логов.
            Если файл не существует, он будет создан автоматически.
    """
    log_dir: str = os.path.dirname(log_file_path)
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)
    logging.basicConfig(
        filename=log_file_path,
        level=logging.INFO,
        format="%(module)s %(asctime)s %(levelname)s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
