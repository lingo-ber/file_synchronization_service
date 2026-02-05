import os
import time
import logging

from .cloud_storage import BaseCloudService

logger = logging.getLogger(__name__)


class Synchronizer:
    """Сервис синхронизации файлов между локальной папкой и облачным хранилищем.

    Отслеживает изменения файлов в локальной папке и синхронизирует их с указанной папкой облачного сервиса.
    Синхронизация выполняется периодически - с интервалом, заданным в настройках.

    Attributes:
        local_dir: Путь к локальной папке.
        cloud_dir: Путь к облачной папке.
        token: Токен для доступа к API.
        period: Интервал синхронизации в секундах.
        cloud_service: Cервис для взаимодействия с облачным хранилищем.
        local_content: Словарь содержимого локальной папки (название файла, дата последнего изменения).
        cloud_content: Словарь содержимого облачной папки (название файла, дата последнего изменения).
    """

    def __init__(
        self,
        local_dir: str,
        cloud_dir: str,
        token: str,
        period: float,
        cloud_service_class: type[BaseCloudService],
    ) -> None:
        """Конструктор класса.

        Args:
            local_dir: Путь к локальной папке.
            cloud_dir: Путь к облачной папке.
            token: Токен для доступа к API.
            period: Интервал синхронизации в секундах.
            cloud_service_class: Класс сервиса для взаимодействия с облачным хранилищем.
        """
        self.local_dir: str = local_dir
        self.cloud_dir: str = cloud_dir
        self.token: str = token
        self.period: float = period
        self.cloud_service: BaseCloudService = cloud_service_class(token, cloud_dir)
        self.local_content: dict[str, float] | None = None
        self.cloud_content: dict[str, float] | None = None

    def start(self) -> None:
        """Запускает синхронизацию локальной и облачной папок.

        Перед синхронизацией проверяет правильность токена для доступа к API
        и определяет содержимое облачной папки.

        Мониторит раз в PERIOD сек. содержимое локальной папки и,
        на основе этого, синхронизирует содержимое облачной папки.

        Если токен при проверке окажется недействительным,
        произойдёт сбой при изначальном чтении содержимого облачной папки
        или при доступе к локальной папке - прнограмма завершится с соответствующим сообщением пользователю.
        """
        # проверка токена для доступа к API облачного сервиса
        if not self.cloud_service.validate_token():
            print("Ошибка: недействительный токен.")
            return
        # определение содержимого облачной папки
        for _ in range(6):
            self.cloud_content = self.cloud_service.get_info()
            if self.cloud_content is None:
                time.sleep(10)
                continue
            break
        else:
            print("Ошибка доступа к облачной папке.")
            return
        # синхронизация
        logger.info(
            "Программа синхронизации файлов начинает работу с директорией %s.",
            self.local_dir,
        )
        try:
            while True:
                self.local_content = self._define_local_state()
                if self.local_content is None:
                    print("Ошибка доступа к локальной папке.")
                    return
                all_filenames: set[str] = set(self.local_content.keys()) | set(
                    self.cloud_content.keys()
                )
                self._synchronize(all_filenames)
                time.sleep(self.period)
        except KeyboardInterrupt:
            logger.info("Программа синхронизации файлов завершена.")
            return

    def _define_local_state(self) -> dict[str, float] | None:
        """Определяет текущий словарь содержимого локальной папки.

        Returns:
            Словарь содержимого локальной папки или None (в случае ошибки сканирования папки).
        """
        local_content: dict[str, float] = {}
        try:
            with os.scandir(self.local_dir) as entries:
                for entry in entries:
                    local_content[entry.name] = entry.stat().st_mtime
            return local_content
        except OSError:
            logger.error("Ошибка сканирования папки %s.", self.local_dir)
            return None

    def _synchronize(self, all_filenames: set[str]) -> None:
        """Синхронизирует локальную и облачную папки.

        Изменяет содержимое облачной папки на основе содержимого локальной.
        Также обновляет словарь содержимого облачной папки.

        Args:
            all_filenames: Неповторяющиеся названия всех файлов (и в локальной папке, и в облачной).
        """
        for filename in all_filenames:
            if filename not in self.cloud_content:
                self._load_or_reload_file_to_cloud(filename, reload=False)
            elif filename not in self.local_content:
                self._delete_file_from_cloud(filename)
            elif self.cloud_content[filename] != self.local_content[filename]:
                self._load_or_reload_file_to_cloud(filename, reload=True)

    def _delete_file_from_cloud(self, filename: str) -> None:
        """Удаляет файл из облака.

        Также обновляет словарь содержимого облачной папки.

        Args:
            filename: Название файла.
        """
        res: bool = self.cloud_service.delete(filename)
        if res:
            self.cloud_content.pop(filename)

    def _load_or_reload_file_to_cloud(
        self, filename: str, reload: bool = False
    ) -> None:
        """Загружает файл в облако.

        Если установлен reload=False, а соответсвующий файл уже есть на облаке, то загрузка отменяется.
        Если reload=True, но соответствующего файла нет на облаке, новый файл всё равно загружается.

        Также обновляет словарь содержимого облачной папки.

        Args:
            filename: Название файла.
            reload: False - просто загружает новый файл, True - перезаписывает облачный файл.
        """
        local_path_to_file: str = os.path.join(self.local_dir, filename)
        if reload:
            res: bool = self.cloud_service.reload(path=local_path_to_file)
        else:
            res = self.cloud_service.load(path=local_path_to_file)
        if res:
            self.cloud_content[filename] = self.local_content[filename]
