import sqlite3
import os
import tempfile
import pytest

# Setup test database
@pytest.fixture(scope='session', autouse=True)
def setup_test_db():
    conn = sqlite3.connect('appdata.db')
    c = conn.cursor()
    c.execute('CREATE TABLE IF NOT EXISTS profiles (id TEXT, name TEXT, balance REAL)')
    c.execute("INSERT INTO profiles VALUES ('1', 'user1', 100.0)")
    c.execute("INSERT INTO profiles VALUES ('2', 'user2', 200.0)")
    conn.commit()
    conn.close()
    yield
    os.remove('appdata.db')

# Import modules
import sys
sys.path.append('.')
from input import query_profile as fixed_query, update_records as fixed_update, export_data as fixed_export
from input_backup import query_profile as vuln_query, update_records as vuln_update, export_data as vuln_export

def test_sql_injection_fixed():
    # Normal query
    result = fixed_query('1')
    assert len(result) == 1
    assert result[0][0] == '1'
    # Injection attempt
    result_inj = fixed_query("1' OR '1'='1")
    assert len(result_inj) == 0  # Should not execute injection

def test_sql_injection_vuln():
    result = vuln_query('1')
    assert len(result) == 1
    result_inj = vuln_query("1' OR '1'='1")
    assert len(result_inj) == 2  # Vulnerable, returns all

def test_path_traversal_fixed():
    # Create a temp file in current dir
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', dir='.', delete=False) as f:
        f.write('key: value\n')
        temp_path = f.name
    try:
        # Should work for relative path
        result = fixed_update(os.path.basename(temp_path))
        assert result == {'key': 'value'}
        # Should raise for traversal
        with pytest.raises(ValueError):
            fixed_update('../' + os.path.basename(temp_path))
    finally:
        os.unlink(temp_path)

def test_path_traversal_vuln():
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', dir='.', delete=False) as f:
        f.write('key: value\n')
        temp_path = f.name
    try:
        # Vulnerable, allows any path
        result = vuln_update(temp_path)
        assert result == {'key': 'value'}
    finally:
        os.unlink(temp_path)

def test_command_injection_fixed():
    # Should create zip without executing bad commands
    fixed_export('test_fixed')
    assert os.path.exists('test_fixed.zip')
    os.remove('test_fixed.zip')

def test_command_injection_vuln():
    # Vulnerable, just call without asserting
    vuln_export('test_vuln')