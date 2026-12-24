"""Testes unitários para persistência de progresso e fila 'Continuar assistindo'."""
from pathlib import Path

from app.core.progress import ProgressStore


def test_progress_store_saves_resumes_and_marks_finished(tmp_path: Path):
    store = ProgressStore(tmp_path / "progress.json")

    # Progresso parcial (40%)
    store.update("series|fallout|2024", "ep1.mkv", 0, 1200_000, 3000_000)
    assert store.resume_position("ep1.mkv") == 1200_000
    assert abs(store.media_ratio("series|fallout|2024") - 0.4) < 0.01
    assert store.continue_watching_keys() == ["series|fallout|2024"]

    # Recarrega do disco para garantir persistência real
    reloaded = ProgressStore(tmp_path / "progress.json")
    assert reloaded.resume_position("ep1.mkv") == 1200_000

    # Ao passar de 92%, marca como assistido e sai de 'Continuar assistindo'
    reloaded.update("series|fallout|2024", "ep1.mkv", 0, 2850_000, 3000_000)
    assert reloaded.resume_position("ep1.mkv") == 0
    assert reloaded.media_ratio("series|fallout|2024") == 0.0
    assert reloaded.continue_watching_keys() == []
