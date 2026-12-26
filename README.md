## Cut and Count - Программа созданная для подсчета шинки для воздуховода и фасанины.

## 🔖 Описание
Cut and Count — это быстрый инструмент для подсчета нарезки шинки для сборки готовых рамок

## 🛠️ Технологии

| Технология | Назначение |
|---|---|
| ![Python](https://img.shields.io/badge/Python_3.11-3776AB?logo=python&logoColor=white) | Язык программирования |
| ![CustomTkinter](https://img.shields.io/badge/CustomTkinter-UI-blue) | Графический интерфейс |
| ![Pandas](https://img.shields.io/badge/Pandas-Excel-150458?logo=pandas&logoColor=white) | Чтение Excel-файлов |
| ![Pillow](https://img.shields.io/badge/Pillow-Image-3776AB) | Экспорт в PNG |
| ![PyArmor](https://img.shields.io/badge/PyArmor-Защита-orange) | Обфускация кода |
| ![PyInstaller](https://img.shields.io/badge/PyInstaller-EXE-black) | Сборка в исполняемый файл |
| ![Poetry](https://img.shields.io/badge/Poetry-Менеджер-60a5fa?logo=poetry&logoColor=white) | Управление зависимостями |
| ![Windows](https://img.shields.io/badge/Windows-Платформа-0078D6?logo=windows&logoColor=white) | Целевая ОС |

## 📦 Функционал

### 🎯 v 1.0
- Программа рассчитывает количество рамок по внутренней логике
- Имеется функция слияния похожих размеров (100х200 и 200х100)
- Имеется возможность сохранения списка в картинке и файле excel

### 🎯 v 1.1
- Добавлен ключ лицензии - теперь необходимо обновлять лицензию
Ключ программы (соль) вписывается с модуле license.py на 13 строке:
```
_SALT_HEX = "DEMO_SALT_NOT_FOR_PRODUCTION"
```
Для создания своей соли придумайте фразу и скомпилируйте в HEX-формате через терминал:
```
poetry run python -c "print('ВАША ФРАЗА'.encode().hex())"
```
- Для работы с ключом требуется keygen
![KEYGEN](./keygen.png)
    
Для генерации ключа необходимо

    1. Ввести начальную дату активации
    2. Срок действия
    3. ID компьютера (можно скопировать из основной версии программы)
    4. Ставить галочку ключа продления (ключ будет с коротким сроком жизни и возможностью прибавлять
    дни - для форс-мажорного случая)
   
    !!! НЕ РАБОТАЕТ, ЕСЛИ ЛИЦЕНЗИЯ КОНЧИЛАСЬ !!!
    Срок ввода такого ключа - 5 минут
    
    5. Генерация и копирование готового ключа.

Ключи защищены и не могут использоваться на одном устройстве дважды. Ключ подходит только для конкретного пк.
P.s. Для получения keygen свяжитесь с автором по почте gordievsky.andrey@yandex.ru

### 🔧 v 1.11
![FIX_1](./fix1.png)

- Фикс основного приложения - добавлена кнопка нового документа. Необходима для расчета изделий из нового документа,
при этом не закрывая программу.

![FIX_KEYGEN](./keygen_fix.png)

-Фикс генератора ключей - добавлена кнопка копирования ключа, так как в ранней версии частично работало выделение
ключа и копирование через комбинацию клавиш, что оказалось не совсем удобным.

## 🚀 Запуск:

- ![Python](https://img.shields.io/badge/Python-≥3.11-3776AB?logo=python&logoColor=white)
- ![Windows](https://img.shields.io/badge/Windows-10/11-0078D6?logo=windows&logoColor=white)
- ![Poetry](https://img.shields.io/badge/Poetry-Менеджер-60a5fa?logo=poetry&logoColor=white)
```
#Основная программа
poetry run python main.py  

#Keygen
poetry run python keygen_gui.py
```

Сборка в exe:
```
#Основная программа
#1 Шифруем код
   poetry run pyarmor gen --output dist/obfuscated main.py
#2 Упаковка 
    poetry run pyinstaller CutAndCount.spec

#Keygen
poetry run pyinstaller --onefile --windowed --name "KeyGen" keygen_gui.py
```

# ⚖️ Лицензия

Этот проект распространяется под проприетарной лицензией. 
Исходный код предоставлен исключительно в ознакомительных целях. 
Коммерческое использование, копирование и модификация без 
письменного разрешения автора запрещены.

Для приобретения лицензии: gordievsky.andrey@yandex.ru

© 2026 Andrey Gordievsky. Все права защищены.
