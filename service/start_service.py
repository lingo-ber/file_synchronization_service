import os
from typing import Any

from service.cloud_storage import BaseCloudService, get_service_class
from service.config import AppConfig
from service.logging_config import init_logging_config
from service.synchronizer import Synchronizer


def main() -> None:
    """Запускает сервис синхронизации файлов.

    Загружает и проверяет конфигурацию, настраивает логирование и запускает синхронизатор в бесконечном цикле.
    """
    # настройка, проверка и получение переменных из config.ini
    path_to_config_ini: str = os.path.join("config.ini")
    app_config: AppConfig = AppConfig(path_to_config_ini)
    app_config.validate()
    sync_values_dict: dict[str, Any] = app_config.get_sync_values()
    service_values_dict: dict[str, Any] = app_config.get_service_values()
    logging_values_dict: dict[str, Any] = app_config.get_logging_values()
    # настройка логирования
    init_logging_config(log_file_path=logging_values_dict["log_file"])
    # создание и активация сервиса синхронизации файлов
    try:
        cloud_service_class: type[BaseCloudService] = get_service_class(
            service_name=service_values_dict["cloud_service"]
        )
    except KeyError:
        print("Ошибка в названии облачного сервиса (указан в config.ini).")
        return
    local_dir: str = sync_values_dict["local_dir"]
    cloud_dir: str = sync_values_dict["cloud_dir"]
    token: str = sync_values_dict["token"]
    period: float = float(sync_values_dict["period"])
    synchronizer = Synchronizer(
        local_dir, cloud_dir, token, period, cloud_service_class
    )
    synchronizer.start()
