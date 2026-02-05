from abc import ABC, abstractmethod


class BaseCloudService(ABC):
    """Базовый класс-сервис для взаимодействия с облачным хранилищем.

    От него должны наследоваться другие классы облачных сервисов.

    Предоставляет методы для загрузки, перезаписи, удаления файлов
    и получения информации о файлах в указанной облачной папке.

    Attributes:
        token: Токен для доступа к API.
        cloud_folder: Путь к облачной папке для синхронизации.
    """

    def __init__(self, token: str, cloud_folder: str) -> None:
        """Конструктор класса.

        Args:
            token: Токен для доступа к API.
            cloud_folder: Путь к облачной папке для синхронизации.
        """
        self.token: str = token
        self.cloud_folder: str = cloud_folder

    @abstractmethod
    def validate_token(self) -> bool:
        """Проверяет токен для доступа к API.

        Returns:
            Результат проверки (True - токен правильный, False - неправильный).
        """
        pass

    @abstractmethod
    def load(self, path: str, overwrite: bool = False) -> bool:
        """Загружает файл в облако.

        Args:
            path: Путь до файла на компьютере пользователя.
            overwrite: Параметр перезаписи (False - загрузка без перезаписи, True - с перезаписью).

        Returns:
            True - успешная загрузка, False - не удалось загрузить файл.
        """
        pass

    def reload(self, path: str) -> bool:
        """Перезаписывает файл в облаке.

        Для загрузки использует метод load с параметром overwrite=True.

        Args:
            path: Путь до файла на компьютере пользователя.

        Returns:
            True - успешная загрузка, False - не удалось загрузить файл.
        """
        res: bool = self.load(path, overwrite=True)
        return res

    @abstractmethod
    def delete(self, filename: str, permanently: bool = True) -> bool:
        """Удаляет файл из облака.

        Args:
            filename: Название удаляемого файла.
            permanently: True - удаляется навсегда, False - удаляется в корзину.

        Returns:
            True - успешное удаление, False - не удалось удалить файл.
        """
        pass

    @abstractmethod
    def get_info(self) -> dict[str, float] | None:
        """Предоставляет информацию о находящихся в облаке файлах (в синхронизированной папке).

        Returns:
            Словарь вида "<название_файла>:<время_последнего_изменения>" или None (если возникли проблемы).
        """
        pass
