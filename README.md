# World Clocks

Аналоговые часы для любых часовых поясов мира (база IANA, с учётом летнего времени). macOS и Windows, PyQt6.

- При запуске открывается окно выбора: отметьте нужные пояса (есть поиск), количество показывается внизу.
- Позже выбор можно изменить: меню «Часовые пояса → Выбрать…» (`Cmd/Ctrl+L`) или правый клик.
- Режим «Поверх всех окон»: меню «Вид» или `Cmd/Ctrl+T`. Выбор сохраняется.

## Запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

## Сборка

```bash
./build_macos.sh        # macOS: dist/WorldClocks.app
build_windows.bat       # Windows: dist\WorldClocks\WorldClocks.exe
```

Обе платформы также собирает GitHub Actions (`.github/workflows/build.yml`).
