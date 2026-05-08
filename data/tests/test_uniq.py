import subprocess
import os
import tempfile
import pytest

CANDIDATE = "./candidate"
REFERENCE = "./uniq_ref"

def run(cmd, stdin=None, cwd=None, env=None):
    """Run command and return (stdout, stderr, returncode)"""
    if isinstance(stdin, str):
        stdin = stdin.encode()
    r = subprocess.run(
        cmd, input=stdin, capture_output=True, cwd=cwd, env=env, timeout=10
    )
    return r.stdout, r.stderr, r.returncode


def run_with_input(input_text, *args, input_file=None, output_file=None):
    """Helper to run uniq with input text, return (stdout, stderr, rc)"""
    if input_file is None:
        with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.txt') as f:
            if isinstance(input_text, str):
                input_text = input_text.encode()
            f.write(input_text)
            input_file = f.name
    
    cmd = [REFERENCE] + list(args) + [input_file]
    if output_file:
        cmd.append(output_file)
    
    stdout, stderr, rc = run(cmd)
    
    # Also run candidate if it exists
    candidate_stdout = b""
    candidate_stderr = b""
    candidate_rc = -1
    if os.path.exists(CANDIDATE):
        cmd_cand = [CANDIDATE] + list(args) + [input_file]
        if output_file:
            cmd_cand.append(output_file)
        candidate_stdout, candidate_stderr, candidate_rc = run(cmd_cand)
    
    os.unlink(input_file)
    return stdout, stderr, rc, candidate_stdout, candidate_stderr, candidate_rc


# Basic functionality tests
def test_basic_duplicate_filtering():
    input_text = b"hello\nhello\nworld\nhello\nworld\nworld\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text)
    assert rc == 0
    assert stdout == b"hello\nworld\nhello\nworld\n"
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_empty_input():
    stdout, _, rc, cout, _, crc = run_with_input(b"")
    assert rc == 0
    assert stdout == b""
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == b""


def test_single_line():
    stdout, _, rc, cout, _, crc = run_with_input(b"single\n")
    assert rc == 0
    assert stdout == b"single\n"
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == b"single\n"


def test_all_same_lines():
    stdout, _, rc, cout, _, crc = run_with_input(b"a\na\na\na\n")
    assert rc == 0
    assert stdout == b"a\n"
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == b"a\n"


def test_no_duplicates():
    stdout, _, rc, cout, _, crc = run_with_input(b"a\nb\nc\nd\ne\n")
    assert rc == 0
    assert stdout == b"a\nb\nc\nd\ne\n"
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


# Flag -c (count) tests
def test_count_flag():
    input_text = b"a\nb\na\nb\nc\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-c")
    assert rc == 0
    assert b"1 a" in stdout
    assert b"1 b" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_count_with_duplicates():
    input_text = b"x\nx\nx\ny\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-c")
    assert rc == 0
    assert b"3 x" in stdout
    assert b"1 y" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


# Flag -d (repeated only) tests
def test_repeated_flag():
    input_text = b"a\nb\na\nb\nc\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-d")
    assert rc == 0
    assert b"a" not in stdout or stdout == b"" or b"c" not in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_repeated_no_duplicates():
    input_text = b"a\nb\nc\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-d")
    assert rc == 0
    assert stdout == b""
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == b""


# Flag -D (all duplicates) tests
def test_all_duplicates_flag():
    # -D prints all duplicate lines (lines that have adjacent duplicates)
    # Input has "a" twice (adjacent), "b" twice (adjacent)
    input_text = b"a\na\nb\nb\nc\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-D")
    assert rc == 0
    assert stdout == b"a\na\nb\nb\n"
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


# Flag -u (unique only) tests
def test_unique_flag():
    input_text = b"a\nb\na\nb\nc\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-u")
    assert rc == 0
    assert b"c" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_unique_all_duplicates():
    input_text = b"a\na\nb\nb\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-u")
    assert rc == 0
    assert stdout == b""
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == b""


# Flag -i (ignore case) tests
def test_ignore_case():
    input_text = b"Hello\nhello\nHELLO\nworld\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-i")
    assert rc == 0
    assert stdout == b"Hello\nworld\n"
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_ignore_case_with_count():
    input_text = b"ABC\nabc\nAbc\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-i", "-c")
    assert rc == 0
    assert b"3" in stdout or b"ABC" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0


# Flag -f (skip fields) tests
def test_skip_fields():
    input_text = b"a b\na d\nc b\nc d\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-f", "1")
    assert rc == 0
    assert b"a b" in stdout
    assert b"c b" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_skip_fields_with_tabs():
    input_text = b"a\t1\na\t2\nb\t1\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-f", "1")
    assert rc == 0
    assert b"a\t1" in stdout
    assert b"b\t1" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


# Flag -s (skip chars) tests
def test_skip_chars():
    input_text = b"apple\napply\napple\nbanana\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-s", "2")
    assert rc == 0
    assert b"apple" in stdout
    assert b"apply" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


# Flag -w (check chars) tests
def test_check_chars():
    input_text = b"apple\napply\nbanana\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-w", "3")
    assert rc == 0
    assert stdout == b"apple\nbanana\n"
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == b"apple\nbanana\n"


# Flag -z (zero-terminated) tests
def test_zero_terminated():
    input_text = b"a\0b\0a\0b\0c\0"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-z")
    assert rc == 0
    assert b"\0" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


# --group tests
def test_group_default():
    input_text = b"a\na\nb\nb\nb\nc\na\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "--group")
    assert rc == 0
    assert b"\n\na" in stdout or stdout.count(b"a") >= 2
    if os.path.exists(CANDIDATE):
        assert crc == 0


def test_group_prepend():
    input_text = b"a\na\nb\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "--group=prepend")
    assert rc == 0
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_group_both():
    input_text = b"a\na\nb\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "--group=both")
    assert rc == 0
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


# --all-repeated tests
def test_all_repeated_default():
    input_text = b"a\na\nb\nb\nc\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "--all-repeated")
    assert rc == 0
    assert b"a" in stdout
    assert b"b" in stdout
    assert b"c" not in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_all_repeated_separate():
    input_text = b"a\na\nb\nb\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "--all-repeated=separate")
    assert rc == 0
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


# Stdin tests
def test_stdin_input():
    input_text = b"a\nb\na\n"
    stdout, stderr, rc = run([REFERENCE], stdin=input_text)
    assert rc == 0
    assert stdout == b"a\nb\na\n"
    if os.path.exists(CANDIDATE):
        cout, cerr, crc = run([CANDIDATE], stdin=input_text)
        assert crc == 0
        assert cout == stdout


# Output file tests
def test_output_file():
    with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.txt') as f:
        f.write(b"a\nb\na\nb\nc\n")
        input_file = f.name
    
    output_file = "/tmp/uniq_test_out.txt"
    
    stdout, stderr, rc = run([REFERENCE, input_file, output_file])
    assert rc == 0
    
    with open(output_file, 'rb') as f:
        content = f.read()
    
    assert content == b"a\nb\na\nb\nc\n"
    os.unlink(input_file)
    os.unlink(output_file)


# Error handling tests
def test_missing_input_file():
    stdout, stderr, rc = run([REFERENCE, "nonexistent_file_12345.txt"])
    assert rc != 0
    assert b"No such file" in stderr or b"cannot open" in stderr.lower()
    if os.path.exists(CANDIDATE):
        cout, cerr, crc = run([CANDIDATE, "nonexistent_file_12345.txt"])
        assert crc != 0


def test_invalid_flag():
    stdout, stderr, rc = run([REFERENCE, "-x"])
    assert rc != 0
    assert b"invalid option" in stderr or b"unrecognized" in stderr.lower()


# Edge cases
def test_blank_lines():
    input_text = b"\n\n\nfirst\n\n\nsecond\n\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text)
    assert rc == 0
    assert b"first" in stdout
    assert b"second" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_leading_spaces():
    input_text = b"  a\n  a\n  b\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text)
    assert rc == 0
    assert b"  a" in stdout
    assert b"  b" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_trailing_spaces():
    input_text = b"a  \nb  \na  \n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text)
    assert rc == 0
    # Trailing spaces make lines different
    assert stdout.count(b"\n") >= 2
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_unicode_input():
    input_text = "café\ncafé\ncafe\ncafe\n".encode('utf-8')
    stdout, _, rc, cout, _, crc = run_with_input(input_text)
    assert rc == 0
    assert b"caf" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0


def test_no_trailing_newline():
    with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.txt') as f:
        f.write(b"no_newline")
        input_file = f.name
    
    stdout, _, rc = run([REFERENCE, input_file])
    assert rc == 0
    assert stdout == b"no_newline\n"
    
    if os.path.exists(CANDIDATE):
        cout, _, crc = run([CANDIDATE, input_file])
        assert crc == 0
        assert cout == b"no_newline\n"
    
    os.unlink(input_file)


def test_large_input():
    input_text = b"line\n" * 1000
    stdout, _, rc, cout, _, crc = run_with_input(input_text)
    assert rc == 0
    assert stdout == b"line\n"
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == b"line\n"


def test_flag_combination_c_d():
    input_text = b"a\nb\na\nb\nc\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-c", "-d")
    assert rc == 0
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_flag_combination_c_u():
    input_text = b"a\nb\na\nb\nc\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-c", "-u")
    assert rc == 0
    assert b"c" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_flag_combination_i_d():
    input_text = b"Hello\nhello\nHELLO\nworld\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-i", "-d")
    assert rc == 0
    assert b"Hello" in stdout or b"hello" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_flag_combination_i_D():
    input_text = b"Hello\nhello\nHELLO\nworld\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-i", "-D")
    assert rc == 0
    assert stdout.count(b"Hello") >= 1 or stdout.count(b"hello") >= 1
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_flag_combination_w_s():
    input_text = b"abc123\ndef123\nabc456\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text, "-w", "2", "-s", "1")
    assert rc == 0
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout


def test_numbers_input():
    with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.txt') as f:
        for i in range(1, 101):
            f.write(f"{i}\n".encode())
            f.write(f"{i}\n".encode())
        input_file = f.name
    
    stdout, _, rc = run([REFERENCE, input_file])
    assert rc == 0
    # Each number appears twice adjacently, uniq collapses to single occurrence
    # So output should be 1,2,3,...,100 (100 lines)
    assert stdout.count(b"\n") == 100
    assert b"1\n" in stdout
    assert b"100\n" in stdout
    
    if os.path.exists(CANDIDATE):
        cout, _, crc = run([CANDIDATE, input_file])
        assert crc == 0
        assert cout == stdout
    
    os.unlink(input_file)


def test_readonly_output_file():
    with tempfile.NamedTemporaryFile(mode='wb', delete=False, suffix='.txt') as f:
        f.write(b"a\nb\na\n")
        input_file = f.name
    
    output_file = "/tmp/uniq_readonly_out.txt"
    with open(output_file, 'w') as f:
        pass
    os.chmod(output_file, 0o444)
    
    stdout, stderr, rc = run([REFERENCE, input_file, output_file])
    assert rc != 0
    assert b"Permission denied" in stderr or b"cannot open" in stderr.lower()
    
    os.chmod(output_file, 0o666)
    os.unlink(input_file)
    os.unlink(output_file)


def test_dev_null_input():
    stdout, _, rc = run([REFERENCE, "/dev/null"])
    assert rc == 0
    assert stdout == b""
    if os.path.exists(CANDIDATE):
        cout, _, crc = run([CANDIDATE, "/dev/null"])
        assert crc == 0
        assert cout == b""


def test_long_lines():
    long_line = b"a" * 10000 + b"\n"
    input_text = long_line + long_line + b"b\n"
    stdout, _, rc, cout, _, crc = run_with_input(input_text)
    assert rc == 0
    assert b"a" * 10000 in stdout
    assert b"b" in stdout
    if os.path.exists(CANDIDATE):
        assert crc == 0
        assert cout == stdout
