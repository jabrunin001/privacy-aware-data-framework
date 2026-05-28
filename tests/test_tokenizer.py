import os
import tempfile
from src.vault.tokenizer import Vault


def test_tokenize_returns_token_and_persists():
    with tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False) as f:
        path = f.name
    v = None
    try:
        v = Vault(path)
        t1 = v.tokenize("email", "alice@example.com")
        t2 = v.tokenize("email", "alice@example.com")
        assert t1 == t2
        assert t1 != "alice@example.com"
    finally:
        if v:
            v.close()
        if os.path.exists(path):
            os.unlink(path)


def test_tokenize_different_values_different_tokens():
    with tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False) as f:
        path = f.name
    v = None
    try:
        v = Vault(path)
        t1 = v.tokenize("email", "alice@example.com")
        t2 = v.tokenize("email", "bob@example.com")
        assert t1 != t2
    finally:
        if v:
            v.close()
        if os.path.exists(path):
            os.unlink(path)


def test_detokenize_round_trip():
    with tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False) as f:
        path = f.name
    v = None
    try:
        v = Vault(path)
        t = v.tokenize("phone", "+1-415-555-0100")
        assert v.detokenize("phone", t) == "+1-415-555-0100"
    finally:
        if v:
            v.close()
        if os.path.exists(path):
            os.unlink(path)


def test_detokenize_missing_returns_none():
    with tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False) as f:
        path = f.name
    v = None
    try:
        v = Vault(path)
        assert v.detokenize("email", "tok_nonexistent") is None
    finally:
        if v:
            v.close()
        if os.path.exists(path):
            os.unlink(path)


def test_forget_removes_token_mapping():
    with tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False) as f:
        path = f.name
    v = None
    try:
        v = Vault(path)
        t = v.tokenize("email", "alice@example.com")
        v.forget("email", "alice@example.com")
        assert v.detokenize("email", t) is None
    finally:
        if v:
            v.close()
        if os.path.exists(path):
            os.unlink(path)
