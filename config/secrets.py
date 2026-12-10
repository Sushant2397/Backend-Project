from os import link
from secrets import token_urlsafe
from tempfile import NamedTemporaryFile


def local_signing_key(directory):
    """Publish one private key even if two development workers start together."""
    path = directory / ".local-key"
    if not path.exists():
        with NamedTemporaryFile(dir=directory, mode="w") as temp:
            temp.write(token_urlsafe(64))
            temp.flush()
            try:
                link(temp.name, path)
            except FileExistsError:
                pass
    return path.read_text()
