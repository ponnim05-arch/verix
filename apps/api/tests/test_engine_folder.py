from app.db.session import make_engine


def test_sqlite_file_in_a_missing_folder_is_created(tmp_path) -> None:  # type: ignore[no-untyped-def]
    db = tmp_path / "does" / "not" / "exist" / "verix.db"
    engine = make_engine(f"sqlite:///{db}")
    with engine.connect():
        pass
    assert db.exists()
    engine.dispose()
