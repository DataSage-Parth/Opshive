import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
from uuid import UUID

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / 'datasets' / 'incidents.json'
CHECKPOINT = ROOT / 'datasets' / 'seed_ingestion_checkpoint.json'
AGENT = 'opshive_seed_loader'


def load_seeds():
    rows = json.loads(DATASET.read_text(encoding='utf-8-sig'))
    ids = [row['incident_id'] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate incident IDs in dataset')
    seeds = [row for row in rows if row['split'] == 'seed']
    if len(rows) != 100 or len(seeds) != 20 or sum(row['split'] == 'evaluation' for row in rows) != 80:
        raise ValueError('Unexpected dataset split; ingestion stopped')
    if len({row['family_id'] for row in seeds}) != 20:
        raise ValueError('Expected one seed per incident family')
    return seeds


def fingerprint(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()


def load_checkpoint(datapack_id, seeds):
    state = json.loads(CHECKPOINT.read_text(encoding='utf-8')) if CHECKPOINT.exists() else {}
    entries = state.setdefault(datapack_id, {})
    for row in seeds:
        entry = entries.get(row['incident_id'])
        if entry and entry['fingerprint'] != fingerprint(row):
            raise RuntimeError('Seed changed since ingestion: ' + row['incident_id'])
    return state, entries


def persist(state):
    CHECKPOINT.parent.mkdir(parents=True, exist_ok=True)
    temp = CHECKPOINT.with_suffix('.tmp')
    temp.write_text(json.dumps(state, indent=2), encoding='utf-8')
    temp.replace(CHECKPOINT)


def memory_text(row):
    return '\n'.join([
        f"Synthetic incident: {row['incident_id']}",
        f"Service: {row['service']}",
        f"Symptoms: {row['incident']}",
        f"Known root cause: {row['expected_root_cause']}",
        f"Expected resolution: {row['expected_resolution']}",
        f"Expected verification: {row['expected_verification']}",
        'Source: synthetic test fixture; not a human-confirmed production fix.'
    ])


async def run(args):
    seeds = load_seeds()
    print(f'Loaded {len(seeds)} seed incidents; 80 evaluation incidents excluded.')
    if not (args.apply or args.verify):
        for row in seeds:
            print(row['incident_id'], '-', row['service'])
        print('Dry run complete. No API requests made.')
        return

    if not args.datapack_id:
        raise ValueError('--datapack-id is required for live operations')
    datapack_id = str(UUID(args.datapack_id))
    os.environ['MEKO_DATAPACK_ID'] = datapack_id
    from services.meko_client import create_conversation, save_memory, search_memory

    state, entries = load_checkpoint(datapack_id, seeds)
    pending = [key for key, entry in entries.items() if entry['status'] == 'pending']
    if pending:
        raise RuntimeError('Uncertain previous write; reconcile before continuing: ' + ', '.join(pending))

    if args.verify:
        candidates = [row for row in seeds if entries.get(row['incident_id'], {}).get('status') == 'stored']
        if not candidates:
            print('No stored, unverified seeds in checkpoint.')
            return
        reader = 'opshive_benchmark_reader'
        conversation = await create_conversation(reader, 'Seed retrieval verification')
        for row in candidates[:args.limit]:
            key = row['incident_id']
            result = await search_memory(row['incident'], conversation, reader, limit=5)
            matches = result.get('results', [])
            expected = set(entries[key]['memory_ids'])
            found = {item.get('id') for item in matches if (item.get('metadata') or {}).get('incident_id') == key}
            if expected & found:
                entries[key]['status'] = 'verified_retrieval'
                persist(state)
                print('VERIFIED RETRIEVAL:', key)
            else:
                print('NOT RETRIEVED:', key, '(no automatic retry)')
        return

    remaining = [row for row in seeds if row['incident_id'] not in entries]
    if not remaining:
        print('All seeds already recorded; no API requests made.')
        return
    conversation = await create_conversation(AGENT, 'OpsHive synthetic seed ingestion')
    for row in remaining[:args.limit]:
        key = row['incident_id']
        entries[key] = {'status': 'pending', 'fingerprint': fingerprint(row)}
        persist(state)
        result = await save_memory(
            text=memory_text(row), conversation_id=conversation, agent_id=AGENT,
            metadata={
                'incident_id': key, 'family_id': row['family_id'],
                'service': row['service'], 'source': 'synthetic_test_fixture',
                'status': 'known_solution', 'lifecycle': 'active', 'version': 1,
                'split': 'seed'
            }
        )
        ids = [item['id'] for item in result.get('results', [])
               if item.get('id') and item.get('event') in {'ADD', 'UPDATE'}]
        if not ids:
            raise RuntimeError('Write not confirmed for ' + key + '; checkpoint left pending')
        entries[key].update(status='stored', memory_ids=ids)
        persist(state)
        print('STORED:', key)
    count = sum(entry['status'] in {'stored', 'verified_retrieval'} for entry in entries.values())
    print(f'Ingestion progress: {count}/{len(seeds)} confirmed writes.')


def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--apply', action='store_true')
    mode.add_argument('--verify', action='store_true')
    parser.add_argument('--datapack-id')
    parser.add_argument('--limit', type=int, default=1, choices=range(1, 21), metavar='1-20')
    args = parser.parse_args()
    try:
        asyncio.run(run(args))
    except Exception as error:
        print(f'Ingestion stopped: {type(error).__name__}: {error}')
        raise SystemExit(1)


if __name__ == '__main__':
    main()
