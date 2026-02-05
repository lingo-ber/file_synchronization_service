from .base_cloud_service import BaseCloudService
from .yandex_disk import YandexDiskService


def get_service_class(service_name: str) -> type[BaseCloudService]:
    """Представляет соответствие между названием сервиса и его python-классом.

    Args:
        service_name: Название сервиса (внутри программы).

    Returns:
        Класс сервиса.

    Raises:
        KeyError: Если указанное название не числится внутри программы.
    """
    cloud_service_choice: dict[str, type[BaseCloudService]] = {
        "yandex_disk": YandexDiskService
    }
    return cloud_service_choice[service_name]
