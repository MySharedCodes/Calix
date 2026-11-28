"""Stage the validated model pack and its optional Windows runtime."""
from hashlib import file_digest
from importlib import metadata
import json
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]


def stage_exercises(models, destination):
    manifest = json.loads((models / 'manifest.json').read_text(encoding='utf-8'))
    hashes = {f'{name}.onnx': manifest['models'][name]['sha256'] for name in ('maggot', 'ant')}
    hashes['tokenizer.json'] = manifest['tokenizer_sha256']
    for filename, expected in hashes.items():
        with (models / filename).open('rb') as handle:
            if file_digest(handle, 'sha256').hexdigest() != expected:
                raise ValueError(f'Exercise component file hash mismatch: {filename}')
    distributions = [metadata.distribution(name) for name in (
        'onnxruntime', 'tokenizers', 'numpy', 'flatbuffers', 'protobuf', 'packaging',
    )]
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'manifest.json').unlink(missing_ok=True)
    for dist in distributions:
        for file in dist.files:
            if '..' in file.parts or '__pycache__' in file.parts or ('tests' in file.parts and file.as_posix() != 'numpy/_core/tests/_natype.py'):
                continue
            source = Path(dist.locate_file(file))
            if source.is_file():
                target = destination / 'runtime' / file
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
    for filename in (*hashes, 'MODEL-LICENSES.md', 'bert-base-chinese-LICENSE.txt', 'manifest.json'):
        shutil.copy2(models / filename, destination / filename)


if __name__ == '__main__':
    stage_exercises(ROOT / 'components/high-school-exercises', ROOT / 'release/components/high-school-exercises')
