"""Select the configured primary database; a failed SQL connection never falls back."""
import json
from pathlib import Path
from .store import Store


def database_config(data_dir):
    path = Path(data_dir) / 'database.json'
    if not path.exists():
        return {'backend': 'sqlite'}
    try:
        config = json.loads(path.read_text(encoding='utf-8'))
        if config['backend'] not in ('sqlite', 'sqlserver'):
            raise ValueError()
        return config
    except (OSError, ValueError, KeyError, TypeError):
        raise ValueError('Дерекқор баптауы дұрыс емес: database.json.') from None


def open_store(data_dir):
    config = database_config(data_dir)
    if config['backend'] == 'sqlserver':
        from .sqlserver import SqlServerStore
        return SqlServerStore(config)
    return Store(Path(data_dir) / 'jukoff.sqlite3')
