import os
from pathlib import Path


ROOT = Path(os.environ["TARGET_PATH"]).resolve()


def action(file):

    path =  (ROOT / file.path).resolve()
    match file.op:
        case "delete":
            delete_file(path);
        case "create":
            create_file(path, file.content);
        case "modify":
            modify_file(path, file.content);


def delete_file(path):
    path.unlink(missing_ok=True)

def create_file(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(content)
    tmp.replace(path)

def modify_file(path, content):
    delete_file(path)
    create_file(path, content)