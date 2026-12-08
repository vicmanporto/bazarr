"""empty message

Revision ID: 0124f9e278fb
Revises: 309dc062d2e4
Create Date: 2026-12-21 21:54:24.686059

"""
from alembic import op
import sqlalchemy as sa
import ast

from app.database import TableEpisodesSubtitles, TableMoviesSubtitles


# revision identifiers, used by Alembic.
revision = '0124f9e278fb'
down_revision = '309dc062d2e4'
branch_labels = None
depends_on = None

bind = op.get_context().bind


def parse_language(language):
    split_language = language.split(':')
    return (
        split_language[0],
        bool(split_language[1] == 'hi') if len(split_language) > 1 else False,
        bool(split_language[1] == 'forced') if len(split_language) > 1 else False
    )


def upgrade():
    # Check and add missing columns
    conn = op.get_bind()

    # Add failedAttempts column to table_episodes if missing
    episodes_cols = conn.exec_driver_sql("PRAGMA table_info(table_episodes)").fetchall()
    episodes_col_names = [col[1] for col in episodes_cols]
    if 'failedAttempts' not in episodes_col_names:
        op.add_column('table_episodes', sa.Column('failedAttempts', sa.Text(), nullable=True))
    if 'missing_subtitles' not in episodes_col_names:
        op.add_column('table_episodes', sa.Column('missing_subtitles', sa.Text(), nullable=True))

    # Add failedAttempts column to table_movies if missing
    movies_cols = conn.exec_driver_sql("PRAGMA table_info(table_movies)").fetchall()
    movies_col_names = [col[1] for col in movies_cols]
    if 'failedAttempts' not in movies_col_names:
        op.add_column('table_movies', sa.Column('failedAttempts', sa.Text(), nullable=True))
    if 'missing_subtitles' not in movies_col_names:
        op.add_column('table_movies', sa.Column('missing_subtitles', sa.Text(), nullable=True))

    # Create indexes conditionally for schema compatibility
    if 'idx_table_episodes_failed_attempts' not in [idx[1] for idx in conn.exec_driver_sql("PRAGMA index_list(table_episodes)").fetchall()]:
        op.create_index('idx_table_episodes_failed_attempts', 'table_episodes', ['failedAttempts'])
    if 'idx_table_movies_failed_attempts' not in [idx[1] for idx in conn.exec_driver_sql("PRAGMA index_list(table_movies)").fetchall()]:
        op.create_index('idx_table_movies_failed_attempts', 'table_movies', ['failedAttempts'])

    # Migrate existing data from table_episodes_subtitles
    episodes_subs = conn.exec_driver_sql("SELECT id, subtitles_count, failed_attempts FROM table_episodes_subtitles").fetchall()
    for ep_sub in episodes_subs:
        episodes_id = ep_sub[0]
        subtitles_count = ep_sub[1]
        failed_attempts = ep_sub[2]
        failed_attempts_str = str(failed_attempts) if failed_attempts else '0'

        conn.exec_driver_sql(
            "UPDATE table_episodes SET failedAttempts = ? WHERE id = ?",
            params=(failed_attempts_str, episodes_id)
        )

    # Migrate existing data from table_movies_subtitles
    movies_subs = conn.exec_driver_sql("SELECT id, subtitles_count, failed_attempts FROM table_movies_subtitles").fetchall()
    for m_sub in movies_subs:
        movies_id = m_sub[0]
        subtitles_count = m_sub[1]
        failed_attempts = m_sub[2]
        failed_attempts_str = str(failed_attempts) if failed_attempts else '0'

        conn.exec_driver_sql(
            "UPDATE table_movies SET failedAttempts = ? WHERE id = ?",
            params=(failed_attempts_str, movies_id)
        )


def downgrade():
    conn = op.get_bind()

    # Drop columns if they exist
    episodes_cols = conn.exec_driver_sql("PRAGMA table_info(table_episodes)").fetchall()
    episodes_col_names = [col[1] for col in episodes_cols]
    if 'failedAttempts' in episodes_col_names:
        op.drop_column('table_episodes', 'failedAttempts')
    if 'missing_subtitles' in episodes_col_names:
        op.drop_column('table_episodes', 'missing_subtitles')

    movies_cols = conn.exec_driver_sql("PRAGMA table_info(table_movies)").fetchall()
    movies_col_names = [col[1] for col in movies_cols]
    if 'failedAttempts' in movies_col_names:
        op.drop_column('table_movies', 'failedAttempts')
    if 'missing_subtitles' in movies_col_names:
        op.drop_column('table_movies', 'missing_subtitles')

    # Drop indexes if they exist
    if 'idx_table_episodes_failed_attempts' in [idx[1] for idx in conn.exec_driver_sql("PRAGMA index_list(table_episodes)").fetchall()]:
        op.drop_index('idx_table_episodes_failed_attempts', table_name='table_episodes')
    if 'idx_table_movies_failed_attempts' in [idx[1] for idx in conn.exec_driver_sql("PRAGMA index_list(table_movies)").fetchall()]:
        op.drop_index('idx_table_movies_failed_attempts', table_name='table_movies')