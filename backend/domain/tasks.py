"""Execute worker tasks for mounting-hole compatibility."""
from core.errors import DomainError
from domain.estimates import calculate


def run(conn,kind,payload):
    if kind=="rank_spares":
        return calculate(conn,payload["code"])
    raise DomainError(422,"Unknown rail compatibility task")
