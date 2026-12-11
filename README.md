# World Clocks

Аналоговые часы для часовых поясов UTC+3 … UTC+14 (12 циферблатов). macOS и Windows, PyQt6.
Окно можно держать поверх всех окон: меню «Вид → Поверх всех окон» или `Ctrl+T` (в macOS `Cmd+T`), либо правый клик. Состояние сохраняется.

## Запуск

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Сборка

macOS (`dist/WorldClocks.app`):
```bash
./build_macos.sh
```

Windows (`dist\WorldClocks\WorldClocks.exe`):
```bat
build_windows.bat
```

Также сборку обеих платформ делает GitHub Actions (`.github/workflows/build.yml`): артефакты `WorldClocks-macOS` и `WorldClocks-Windows` на странице запуска workflow.
