from logging.config import fileConfig

from alembic import context

from app import models  # Регистрируем все семь таблиц в Base.metadata
from app.db.base import Base
from app.db.engine import engine

config = context.config
if config.config_file_name and not config.attributes.get("test_engine"):
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

if context.is_offline_mode():
    context.configure(url=engine.url, target_metadata=target_metadata,
                      literal_binds=True, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    with config.attributes.get("test_engine", engine).connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata,
                          render_as_batch=True, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()

