"""Testes unitários para o scanner e parser de filmes, séries e temporadas."""
from pathlib import Path

from app.core.scanner import natural_key, parse_name, scan_library


def test_parse_name_extracts_title_and_year():
    assert parse_name("Matrix (1999) [1080p]") == ("Matrix", "1999")
    assert parse_name("Interestelar.2014.BluRay.x264") == ("Interestelar", "2014")
    assert parse_name("Fallout") == ("Fallout", "")


def test_natural_key_orders_numbers_naturally():
    names = ["ep10.mkv", "ep2.mkv", "ep1.mkv"]
    assert sorted(names, key=natural_key) == ["ep1.mkv", "ep2.mkv", "ep10.mkv"]


def test_scan_library_ignores_extras_and_groups_seasons(tmp_path: Path):
    # Filme com pasta Extras deve continuar sendo filme
    movie_dir = tmp_path / "The Dark Knight (2008)"
    movie_dir.mkdir()
    (movie_dir / "dark_knight.mkv").write_bytes(b"")
    extras = movie_dir / "Extras"
    extras.mkdir()
    (extras / "trailer.mp4").write_bytes(b"")

    # Série com 2 temporadas e nomes sujos
    series_dir = tmp_path / "Fallout (2024)"
    (series_dir / "Season 1").mkdir(parents=True)
    (series_dir / "Season 2").mkdir(parents=True)
    (series_dir / "Season 1" / "Fallout.S01E01.The.End.1080p.WEB-DL.mkv").write_bytes(b"")
    (series_dir / "Season 1" / "Fallout.S01E02.The.Target.1080p.mkv").write_bytes(b"")
    (series_dir / "Season 2" / "Fallout.S02E01.mkv").write_bytes(b"")

    items = scan_library(tmp_path)
    by_title = {m.title: m for m in items}

    assert by_title["The Dark Knight"].kind == "movie"
    assert len(by_title["The Dark Knight"].files) == 1

    fallout = by_title["Fallout"]
    assert fallout.kind == "series"
    assert fallout.seasons == [1, 2]
    s1 = fallout.episodes_for_season(1)
    assert len(s1) == 2
    assert s1[0].number == 1
    assert s1[0].title == "The End"
    assert s1[1].title == "The Target"
    s2 = fallout.episodes_for_season(2)
    assert len(s2) == 1
    assert s2[0].title == "S02E01"
