"""Recursos do processo da R31 e simetria das ações no plano da placa."""
import pytest
from w250 import recursos31


def test_cgroup(tmp_path):
    def put(arq,valor):
        (tmp_path/arq).write_text(str(valor))
    assert recursos31.disponivel(tmp_path) is None
    put("memory.max",1000)
    put("memory.current",300)
    assert recursos31.disponivel(tmp_path)==700
    put("memory.stat","anon 100\nactive_file 50\ninactive_file 80\n")
    assert recursos31.disponivel(tmp_path)==740
    put("memory.max","max")
    assert recursos31.disponivel(tmp_path) is None
    (tmp_path/"memory").mkdir()
    put("memory/memory.limit_in_bytes",2000)
    put("memory/memory.usage_in_bytes",500)
    put("memory/memory.stat","inactive_file 10\ntotal_inactive_file 120")
    assert recursos31.disponivel(tmp_path)==1560


@pytest.mark.parametrize("acoes,reserva",[
    ([100,0,0,0,0],1200),([0,14,0,0,0],1120),([-70,14,0,0,16.8],1120),
    ([0,0,10,4,0],1120),([0,14,0,5,0],2060),([0,0,0,5,5],2060),
    ([0,0,20,0,8],2060),([-15,10,10,0,0],2060)])
def test_reserva_reflexao(acoes,reserva):
    p=dict(i=8,tipo="D38",d=10,acoes=acoes)
    assert recursos31.reserva_mib(p)==reserva
    assert recursos31.reserva_mib(dict(p,i=9))>=reserva


def test_escassez_nao_libera_resultado(monkeypatch):
    monkeypatch.setattr(recursos31,"disponivel",lambda:300*1024**2)
    with pytest.raises(ValueError,match="300 MiB"):
        recursos31.conferir(dict(i=8,tipo="D38",d=10,acoes=[0.,14.,0.,0.,0.]))
