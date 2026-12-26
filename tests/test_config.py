"""Rutas de `Settings`: una relativa se resuelve contra la raíz del repo (issue #13)."""

from project.config import RAIZ, Settings


def test_las_rutas_relativas_se_resuelven_contra_la_raiz_y_no_contra_el_cwd(
    tmp_path, monkeypatch
):
    # Un kernel de Jupyter arranca en notebooks/EDA/: `data` debe seguir siendo
    # la del repo, no notebooks/EDA/data (que, si existiera, se leería sin aviso).
    monkeypatch.chdir(tmp_path)
    s = Settings(
        _env_file=None,
        data_root="data",
        gtfs_dir="data/raw/gtfs",
        gtfs_zip="data/raw/gtfs/x.zip",
        model_path="models/m.pkl",
    )
    assert s.data_root == RAIZ / "data"
    assert s.gtfs_dir == RAIZ / "data" / "raw" / "gtfs"
    assert s.gtfs_zip == RAIZ / "data" / "raw" / "gtfs" / "x.zip"
    assert s.model_path == RAIZ / "models" / "m.pkl"


def test_las_rutas_absolutas_no_cambian(tmp_path):
    # La Pi y la demo apuntan a su propia carpeta: /srv/tfm-data no se toca.
    s = Settings(_env_file=None, data_root=tmp_path, model_path=tmp_path / "m.pkl")
    assert s.data_root == tmp_path
    assert s.model_path == tmp_path / "m.pkl"
