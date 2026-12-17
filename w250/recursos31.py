"""Reserva de memória para uma análise por vez no servidor."""
from pathlib import Path


def disponivel(root=Path("/sys/fs/cgroup")):
    """Espaço remanescente no contêiner de produção quando o limite é conhecido."""
    for a, b in [
        ("memory.max", "memory.current"),
        ("memory/memory.limit_in_bytes", "memory/memory.usage_in_bytes"),
    ]:
        try:
            limite = int((root / a).read_text())
            usado = int((root / b).read_text())
        except (ValueError, OSError):
            continue
        # Parte do cache inativo de arquivos pode ser devolvida pelo Linux.
        # Descontar apenas metade e nunca incluir memória anônima ou ativa.
        try:
            campos = dict(linha.split() for linha in (root / a).with_name("memory.stat").read_text().splitlines())
            inativo = int(campos.get("total_inactive_file", campos.get("inactive_file",0)))
        except (ValueError, OSError):
            inativo = 0
        return limite - usado + max(0, min(inativo, usado)) // 2
    return None


def reserva_mib(p):
    """Reserva do subprocesso considerando os mesmos planos de reflexão de execucao."""
    _,mx,my,vx,vy=p["acoes"]
    if not any((mx,my,vx,vy)):
        return 1200
    meia = (not my and not vx) or (not mx and not vy)
    # A medição de pico foi feita na geometria H de quatro hastes D38.
    # Outras malhas preservam a reserva maior para a fatoração completa.
    padrao = (p.get("perfil") is None and p.get("i")==8 and p.get("tipo")=="D38" and p.get("d")==10
              and p.get("alma",6)==6 and p.get("solda","filetes")=="filetes")
    if meia:
        return 1120 if padrao else 1550
    return 2060 if padrao else 2600


def conferir(p):
    livre = disponivel()
    reserva = reserva_mib(p)
    if livre is not None and livre < reserva * 1024**2:
        raise ValueError(
            f"Memória disponível insuficiente para calcular esta combinação no servidor. "
            f"Disponibilidade estimada de {max(0,livre)//1024**2} MiB e reserva de {reserva} MiB. "
            "Salve as entradas do MEF no painel lateral e execute a mesma combinação localmente. "
            "Os casos já calculados ficam no painel lateral."
        )
