import json
from pathlib import Path

from catalog_readiness_audit_v0_67 import build_report

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / 'data' / 'toyota_tsb_0009_23_corolla_v0_6.json'
SOURCE_URL = 'https://static.nhtsa.gov/odi/tsbs/2023/MC-10235216-9999.pdf'
EXPECTED_DTCS = {'P0171', 'P0174', 'P0087'}
EXPECTED_SCOPES = {
    (2018, '2ZR', 'USA'),
    (2019, '2ZR', 'USA'),
    (2020, 'M20', 'USA'),
}


def load_data():
    return json.loads(DATA_PATH.read_text(encoding='utf-8'))


def test_corolla_dtc_rows_have_source_locator_and_remain_pending():
    data = load_data()
    assert {row['code'] for row in data['dtcs']} == EXPECTED_DTCS
    for row in data['dtcs']:
        assert row['review_state'] == 'pending_review'
        assert row['source_locator'] == 'PDF p.3, Introduction, Diagnostic Trouble Codes list'


def test_fitments_match_declared_vehicle_scope_and_have_two_part_evidence():
    data = load_data()
    scopes = {
        (row['model_year'], row['engine_code'], row['market'])
        for row in data['vehicle_scopes']
    }
    assert scopes == EXPECTED_SCOPES
    assert len(data['fitments']) == 9
    for row in data['fitments']:
        assert (row['model_year'], row['engine_code'], row['market']) in scopes
        assert row['dtc'] in EXPECTED_DTCS
        assert row['review_state'] == 'pending_review'
        assert 'PDF p.1, Applicability' in row['source_locator']
        assert 'PDF p.3, Introduction, DTC list' in row['source_locator']


def test_vehicle_scope_locators_match_exact_corolla_applicability_rows():
    data = load_data()
    for row in data['vehicle_scopes']:
        assert row['make'] == 'Toyota'
        assert row['model'] == 'Corolla'
        assert row['market'] == 'USA'
        assert row['review_state'] == 'pending_review'
        assert 'PDF p.1, Applicability' in row['source_locator']
    y2020 = next(row for row in data['vehicle_scopes'] if row['model_year'] == 2020)
    assert y2020['vds'] == 'B4RBE, M4RCE, P4RCE, S4RCE, T4RCE'
    assert y2020['engine_code'] == 'M20'
    assert y2020['drive_type'] == '2WD'


def test_audit_no_longer_reports_missing_review_state_but_still_blocks_publication():
    report = build_report(ROOT / 'data')
    corolla = next(x for x in report['datasets'] if x['file'] == DATA_PATH.name)
    assert corolla['review_state_counts']['missing'] == 0
    assert corolla['review_state_counts']['explicit'] == 16
    assert corolla['review_state_counts']['pending'] == 16
    assert corolla['publish_ready'] is False
    assert corolla['review_state_counts']['approved_or_published'] == 0


def test_corolla_pressure_inspection_manual_gap_is_explicit_and_pending():
    data = load_data()
    gaps = data['source_gaps']
    assert len(gaps) == 1
    gap = gaps[0]
    assert gap['id'] == 'COROLLA_FUEL_PRESSURE_INSPECTION_MANUAL_NOT_LISTED'
    assert gap['review_state'] == 'pending_review'
    assert 'PDF p.6' in gap['source_locator']
    assert 'Toyota TIS' in gap['required_action_ar']
    assert len(gap['applies_to']) == 3


def test_technical_value_projection_matches_verified_baseline_hash():
    import hashlib
    report = json.loads((ROOT / 'TECHNICAL_VALUE_DIFF_v0_68.json').read_text(encoding='utf-8'))
    data = load_data()
    projection = {
        'vehicle_scopes': [
            {k: row.get(k) for k in ('make', 'model', 'model_year', 'engine_code', 'market', 'vds', 'drive_type')}
            for row in data['vehicle_scopes']
        ],
        'dtcs': [
            {k: row.get(k) for k in ('code', 'scope', 'title_ar', 'note')}
            for row in data['dtcs']
        ],
        'fitments': [
            {k: row.get(k) for k in ('model_year', 'engine_code', 'market', 'dtc')}
            for row in data['fitments']
        ],
        'procedures': [
            {k: value for k, value in row.items() if k not in ('review_state', 'source_locator')}
            for row in data['procedures']
        ],
        'limitations': data['limitations'],
    }
    digest = hashlib.sha256(
        json.dumps(projection, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()
    ).hexdigest()
    assert report['technical_projection_unchanged'] is True
    assert report['technical_values_modified'] is False
    assert report['unexpected_change_paths'] == []
    assert digest == report['technical_projection_sha256_after']
