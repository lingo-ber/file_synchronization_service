import logging
import os

import requests
from requests import Response

from service.cloud_storage import BaseCloudService

logger = logging.getLogger(__name__)


class YandexDiskService(BaseCloudService):
    """Сервис для взаимодействия с облачным хранилищем Яндекс Диска.

    Предоставляет методы для загрузки, перезаписи, удаления файлов
    и получения информации о файлах в указанной облачной папке.

    Attributes:
        token: OAuth-токен для доступа к API.
        cloud_folder: Путь к облачной папке для синхронизации.
        base_url: URL для запросов на: удаление файла, получение информации о файлах.
        loading_url: URL для запросов на: получение URL для загрузки файла, получение URL для перезаписи файла.
        headers: Словарь заголовков для запросов с авторизацией.

    """

    def __init__(self, token: str, cloud_folder: str) -> None:
        """Конструктор класса.

        Args:
            token: OAuth-токен для доступа к API.
            cloud_folder: Путь к облачной папке для синхронизации.
        """
        super().__init__(token, cloud_folder)
        self.base_url: str = "https://cloud-api.yandex.net/v1/disk/resources"
        self.loading_url: str = "https://cloud-api.yandex.net/v1/disk/resources/upload"
        self.headers: dict[str, str] = {"Authorization": f"OAuth {token}"}

    def validate_token(self) -> bool:
        """Проверяет токен.

        Returns:
            Результат проверки (True - токен правильный, False - неправильный).
        """
        try:
            response = requests.get(
                "https://cloud-api.yandex.net/v1/disk", headers=self.headers, timeout=10
            )
            return response.status_code == 200
        except requests.exceptions.RequestException:
            return False

    def load(self, path: str, overwrite: bool = False) -> bool:
        """Загружает файл в облако.

        Вначале делает запрос на получение URL для загрузки,
        а затем по этому URL загружает нужный файл.

        Args:
            path: Путь до файла на компьютере пользователя.
            overwrite: Параметр перезаписи (False - загрузка без перезаписи, True - с перезаписью).

        Returns:
            True - успешная загрузка, False - не удалось загрузить файл.
        """
        filename: str = os.path.basename(path)
        load_word: str = "перезаписан" if overwrite else "записан"
        data: dict | None = self._get_data_for_loading_request(
            filename, overwrite, load_word
        )
        if data is None:
            return False
        res: bool = self._load_or_reload_file(
            path, method=data["method"], url=data["href"], load_word=load_word
        )
        return res

    def _get_data_for_loading_request(
        self, filename: str, overwrite: bool, load_word: str = "загружен"
    ) -> dict | None:
        """Запрашивает URL для загрузки файла в облако.

        Args:
            filename: Название файла.
            overwrite: Параметр перезаписи (False - загрузка без перезаписи, True - с перезаписью).
            load_word: Слово для вставки в лог (либо "записан", либо "перезаписан",
                в зависимости от режима загрузки, или общее - "загружен").

        Returns:
            Данные ответа с URL для обращения к загрузчику файлов
                или None (если возникла ошибка соединения или вернулся ответ с неожидаемым HTTP-статусом).
        """
        cloud_path: str = os.path.join(self.cloud_folder, filename)
        overwrite_str: str = "true" if overwrite else "false"
        params: dict = {"path": cloud_path, "overwrite": overwrite_str}
        try:
            response: Response = requests.get(
                self.loading_url, params=params, headers=self.headers, timeout=10
            )
        except requests.exceptions.RequestException:
            logger.error("Файл %s не %s. Ошибка соединения.", filename, load_word)
            return None
        if response.status_code != 200:
            logger.error(
                "Файл %s не %s. Неожидаемый HTTP-статус ответа.", filename, load_word
            )
            return None
        return response.json()

    @staticmethod
    def _load_or_reload_file(
        path: str, method: str, url: str, load_word: str = "загружен"
    ) -> bool:
        """Загружает файл в облако.

        В зависимости от ранее полученного URL для запроса,
        загружает либо без, либо с перезаписью этого файла в облачном хранилище.
        Если при загрузке без перезаписи такой файл уже есть в облаке, загрузка отменяется.
        Если загрузка происходит с перезаписью, то старый файл удаляется из облака, и загружается новый.

        Args:
            path: Путь до файла на компьютере пользователя.
            method: HTTP-метод запроса.
            url: URL запроса.
            load_word: Слово для вставки в лог (либо "записан", либо "перезаписан",
                в зависимости от режима загрузки, или общее - "загружен").

        Returns:
            True - успешная загрузка, False - не удалось загрузить файл.
        """
        filename: str = os.path.basename(path)  # для лога
        try:
            with open(path, "rb") as file:
                response: Response = requests.request(
                    method, url, files={"file": file}, timeout=10
                )
        except requests.exceptions.RequestException:
            logger.error("Файл %s не %s. Ошибка соединения.", filename, load_word)
            return False
        except OSError:
            logger.error(
                "Файл %s не %s. Ошибка операции с файлом.", filename, load_word
            )
            return False
        if response.status_code != 201:
            logger.error(
                "Файл %s не %s. Неожидаемый HTTP-статус ответа.", filename, load_word
            )
            return False
        logger.info("Файл %s успешно %s.", filename, load_word)
        return True

    def delete(self, filename: str, permanently: bool = True) -> bool:
        """Удаляет файл из облака.

        Args:
            filename: Название удаляемого файла.
            permanently: True - удаляется навсегда, False - удаляется в корзину.

        Returns:
            True - успешное удаление, False - не удалось удалить файл.
        """
        cloud_path: str = os.path.join(self.cloud_folder, filename)
        permanently_str: str = "true" if permanently else "false"
        params: dict[str, str] = {"path": cloud_path, "permanently": permanently_str}
        try:
            response: Response = requests.delete(
                self.base_url, params=params, headers=self.headers, timeout=10
            )
        except requests.exceptions.RequestException:
            logger.error("Файл %s не удалён. Ошибка соединения.", filename)
            return False
        if response.status_code != 204:
            logger.error("Файл %s не удалён. Неожидаемый HTTP-статус ответа.", filename)
            return False
        logger.info("Файл %s успешно удалён.", filename)
        return True

    def get_info(self) -> dict[str, float] | None:
        """Предоставляет информацию о находящихся в облаке файлах (в синхронизированной папке).

        Делает GET-запрос на облако и преобразует полученную метаинформацию
        в словарь вида "<название_файла>:<время_последнего_изменения>".

        Returns:
            Словарь с нужной информацией
                или None (если возникла ошибка соединения или вернулся ответ с неожидаемым HTTP-статусом).
        """
        metainfo: dict | None = self._get_metainfo()
        if metainfo is None:
            return None
        cloud_state: dict[str, float] = self._transform_to_cloud_state(metainfo)
        return cloud_state

    def _get_metainfo(self) -> dict | None:
        """Запрашивает (запрос к облачному хранищлищу) метаинформацию о файлах в синхронизируемой облачной папке.

        Returns:
            Словарь с метаинформацией
                или None (если возникла ошибка соединения или вернулся ответ с неожидаемым HTTP-статусом).
        """
        params: dict[str, str] = {"path": self.cloud_folder}
        try:
            response: Response = requests.get(
                self.base_url, params=params, headers=self.headers, timeout=10
            )
        except requests.exceptions.RequestException:
            logger.error(
                "Не удалось получить информацию из облачного хранилища. Ошибка соединения."
            )
            return None
        if response.status_code != 200:
            logger.error(
                "Не удалось получить информацию из облачного хранилища. Неожидаемый HTTP-статус ответа."
            )
            return None
        return response.json()

    @staticmethod
    def _transform_to_cloud_state(metainfo: dict) -> dict:
        """Преобразует метаинформацию в информацию о названии каждого файла и времени его последнего изменения.

        "Обрезает" метаинформацию, оставляя только нужное для дальнейших сравнений локальной и облачной папок.

        Args:
            metainfo: Метаинформация о файлах в синхронизируемой папке облака.

        Returns:
            Словарь с нужной информацией (название, время последнего изменения).
        """
        cloud_state: dict[str, float] = {
            file_data["name"]: file_data["modified"]
            for file_data in metainfo["_embedded"]["items"]
        }
        return cloud_state
