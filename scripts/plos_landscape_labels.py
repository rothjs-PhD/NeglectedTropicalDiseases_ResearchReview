"""Use the publication dashboard classifier in offline Atlas builds."""

import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]


def journal_labels(records):
    script = """
import {readFileSync} from 'node:fs';
import {createClassifier} from './docs/publications/landscape-model.mjs';
const taxa = JSON.parse(readFileSync('./docs/publications/landscape-taxa.json', 'utf8'));
const classify = createClassifier(Object.keys(taxa));
const rows = JSON.parse(readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(Object.fromEntries(rows.map(row => [row.d, classify(row)]))));
"""
    result = subprocess.run(["node", "--input-type=module", "-e", script], cwd=ROOT,
                            input=json.dumps(records), capture_output=True, text=True,
                            encoding="utf-8", check=True)
    return json.loads(result.stdout)
