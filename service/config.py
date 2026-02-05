import os
import sys
from configparser import ConfigParser
from typing import Any


class AppConfig:
    """Класс для работы с конфигурационным файлом config.ini.

    Предоставляет методы для загрузки, валидации и извлечения параметров из конфигурационного файла.

    Attributes:
        config: Объект ConfigParser с загруженной конфигурацией (до инициализации - None).
    """

    def __init__(self, path_to_config_ini: str) -> None:
        """Инициализирует конфигурацию из файла.

        Программа завершается, если конфигурационный файл не найден.

        Args:
            path_to_config_ini: Абсолютный или относительный от этого модуля путь к конфигурационному файлу config.ini.
        """
        self.config: ConfigParser = ConfigParser()
        read_files: list[str] = self.config.read(path_to_config_ini)
        if not read_files:
            print(f"Ошибка: файл config.ini не найден по пути {path_to_config_ini}")
            sys.exit(1)

    def validate(self) -> None:
        """Проверяет корректность конфигурации.

        При обнаружении ошибки выводит сообщение и завершает программу.
        """
        if not self._check_sections_exists():
            sys.exit(1)
        if not self._check_keys_in_sync_section():
            sys.exit(1)
        if not self._check_keys_in_service_section():
            sys.exit(1)
        if not self._check_keys_in_logging_section():
            sys.exit(1)
        if not self._check_local_dir():
            sys.exit(1)
        if not self._check_period():
            sys.exit(1)

    def _check_sections_exists(self) -> bool:
        """Проверяет наличие обязательных секций в конфигурации.

        Returns:
            True, если все обязательные секции присутствуют, иначе False.
        """
        sections_in_config = ["sync", "service", "logging"]
        for section in sections_in_config:
            if section not in self.config:
                print(f"Ошибка: в файле config.ini отсутствует секция {section}.")
                return False
        return True

    def _check_keys_in_sync_section(self) -> bool:
        """Проверяет наличие обязательных ключей в секции [sync].

        Returns:
            True, если все обязательные ключи присутствуют, иначе False.
        """
        sync_section_keys = ["local_dir", "cloud_dir", "token", "period"]
        for key in sync_section_keys:
            if key not in self.config["sync"]:
                print(
                    f"Ошибка: в секции 'sync' файла config.ini отсутствует ключ {key}."
                )
                return False
        return True

    def _check_keys_in_service_section(self) -> bool:
        """Проверяет наличие обязательных ключей в секции [service].

        Returns:
            True, если все обязательные ключи присутствуют, иначе False.
        """
        service_section_keys = ["cloud_service"]
        for key in service_section_keys:
            if key not in self.config["service"]:
                print(
                    f"Ошибка: в секции 'service' файла config.ini отсутствует ключ {key}."
                )
                return False
        return True

    def _check_keys_in_logging_section(self) -> bool:
        """Проверяет наличие обязательных ключей в секции [logging].

        Returns:
            True, если все обязательные ключи присутствуют, иначе False.
        """
        logging_section_keys = ["log_file"]
        for key in logging_section_keys:
            if key not in self.config["logging"]:
                print(
                    f"Ошибка: в секции 'logging' файла config.ini отсутствует ключ {key}."
                )
                return False
        return True

    def _check_local_dir(self) -> bool:
        """Проверяет существование локальной директории.

        Returns:
            True, если директория существует, иначе False.
        """
        local_dir: str = self.config["sync"]["local_dir"]
        if not os.path.exists(local_dir):
            print(f"Ошибка: локальная папка '{local_dir}' не существует.")
            return False
        if not os.path.isdir(local_dir):
            print(f"Ошибка: '{local_dir}' не является папкой.")
            return False
        return True

    def _check_period(self) -> bool:
        """Проверяет корректность параметра period.

        Returns:
            True, если period является положительным числом, иначе False.
        """
        period_str: str = self.config["sync"]["period"]
        try:
            period = float(period_str)
        except ValueError:
            print(f"Ошибка: period '{period_str}' не является числом.")
            return False
        if period <= 0:
            print("Ошибка: period должен быть положительным числом.")
            return False
        return True

    def get_sync_values(self) -> dict[str, Any]:
        """Извлекает все значения из секции [sync].

        Returns:
            Словарь с параметрами синхронизации.
        """
        return {key: value for key, value in self.config["sync"].items()}

    def get_service_values(self) -> dict[str, Any]:
        """Извлекает все значения из секции [service].

        Returns:
            Словарь с параметрами сервиса.
        """
        return {key: value for key, value in self.config["service"].items()}

    def get_logging_values(self) -> dict[str, Any]:
        """Извлекает все значения из секции [logging].

        Returns:
            Словарь с параметрами логирования.
        """
        return {key: value for key, value in self.config["logging"].items()}
