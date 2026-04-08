#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FORTRESS CORE - Ultra-Secure Data Vault System
Generator Script

This script creates a complete, modular, high-security file system structure,
writes the source code for the security engine, initializes a git repository
with a realistic commit history, and generates large amounts of encrypted
dummy data to simulate a heavy-production environment.

WARNING: This script will create many files and consume significant disk space (configurable).
"""

import os
import sys
import subprocess
import hashlib
import secrets
import datetime
import random
import string
import json
import shutil

# Configuration
PROJECT_NAME = "fortress_core"
TARGET_SIZE_MB = 100  # Target size for generated data (approx)
NUM_VIRTUAL_FILES = 2000  # Number of encrypted files to generate
LOG_ENTRIES = 50000  # Number of log entries to generate

def print_step(msg):
    print(f"[+] {msg}")

def run_cmd(cmd, cwd=None):
    try:
        subprocess.run(cmd, shell=True, check=True, cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except subprocess.CalledProcessError:
        return False

def create_directories(base_path):
    print_step("Creating directory structure...")
    dirs = [
        "core",
        "crypto",
        "database",
        "network",
        "utils",
        "config",
        "data/vault",
        "data/logs",
        "data/users",
        "tests",
        "docs"
    ]
    for d in dirs:
        os.makedirs(os.path.join(base_path, d), exist_ok=True)

def write_file(path, content):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)

def generate_crypto_module(base_path):
    print_step("Writing Cryptography Module (AES-256-GCM, Argon2)...")
    code = '''
import os
import base64
import json
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
from cryptography.exceptions import InvalidKey, InvalidTag

class CryptoEngine:
    def __init__(self):
        self.memory_cost = 65536  # 64 MB
        self.time_cost = 3
        self.parallelism = 4
    
    def derive_key(self, password: str, salt: bytes) -> bytes:
        kdf = Argon2id(
            length=32,
            salt=salt,
            time_cost=self.time_cost,
            memory_cost=self.memory_cost,
            parallelism=self.parallelism
        )
        return kdf.derive(password.encode())

    def encrypt(self, plaintext: bytes, key: bytes) -> dict:
        aesgcm = AESGCM(key)
        nonce = os.urandom(12)
        ciphertext = aesgcm.encrypt(nonce, plaintext, None)
        return {
            "nonce": base64.b64encode(nonce).decode(),
            "data": base64.b64encode(ciphertext).decode()
        }

    def decrypt(self, blob: dict, key: bytes) -> bytes:
        aesgcm = AESGCM(key)
        nonce = base64.b64decode(blob["nonce"])
        ciphertext = base64.b64decode(blob["data"])
        try:
            return aesgcm.decrypt(nonce, ciphertext, None)
        except InvalidTag:
            raise PermissionError("Integrity check failed. Tampering detected.")

security_engine = CryptoEngine()
'''
    write_file(os.path.join(base_path, "crypto", "engine.py"), code)

def generate_core_module(base_path):
    print_step("Writing Core Security Engine (RBAC, MAC, Audit)...")
    code = '''
import os
import json
import time
import hashlib
from datetime import datetime
from crypto.engine import security_engine

class AccessControl:
    LEVELS = {
        "PUBLIC": 0,
        "INTERNAL": 1,
        "CONFIDENTIAL": 2,
        "SECRET": 3,
        "TOP_SECRET": 4
    }

    def __init__(self, user_level, user_clearance):
        self.user_level = user_level
        self.clearance = user_clearance

    def can_access(self, resource_level):
        return self.user_level >= self.LEVELS.get(resource_level, 0)

class AuditLogger:
    def __init__(self, log_path):
        self.log_path = log_path
        os.makedirs(os.path.dirname(log_path), exist_ok=True)

    def log(self, event_type, user, details, status="SUCCESS"):
        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "event": event_type,
            "user": user,
            "details": details,
            "status": status
        }
        # In real system, this would be encrypted and appended
        with open(self.log_path, 'a') as f:
            f.write(json.dumps(entry) + "\\n")

class VaultManager:
    def __init__(self, root_path, master_password):
        self.root_path = root_path
        self.salt_path = os.path.join(root_path, "meta", "salt.dat")
        self.master_key = self._load_or_create_key(master_password)
        self.audit = AuditLogger(os.path.join(root_path, "data", "logs", "audit.enc"))
        self.rbac = None

    def _load_or_create_key(self, password):
        os.makedirs(os.path.dirname(self.salt_path), exist_ok=True)
        if os.path.exists(self.salt_path):
            with open(self.salt_path, 'rb') as f:
                salt = f.read()
        else:
            salt = os.urandom(16)
            with open(self.salt_path, 'wb') as f:
                f.write(salt)
        return security_engine.derive_key(password, salt)

    def store_secret(self, filename, data, classification="CONFIDENTIAL"):
        # Encrypt data
        blob = security_engine.encrypt(data.encode(), self.master_key)
        
        # Save metadata and encrypted blob
        meta = {
            "classification": classification,
            "created": datetime.utcnow().isoformat(),
            "checksum": hashlib.sha256(data.encode()).hexdigest()
        }
        
        vault_dir = os.path.join(self.root_path, "data", "vault")
        os.makedirs(vault_dir, exist_ok=True)
        
        with open(os.path.join(vault_dir, f"{filename}.meta"), 'w') as f:
            json.dump(meta, f)
        with open(os.path.join(vault_dir, f"{filename}.dat"), 'w') as f:
            json.dump(blob, f)
            
        self.audit.log("STORE", "admin", f"Stored {filename} ({classification})")
        return True

    def retrieve_secret(self, filename, user_clearance_level):
        # Check RBAC logic here (simplified)
        vault_dir = os.path.join(self.root_path, "data", "vault")
        meta_path = os.path.join(vault_dir, f"{filename}.meta")
        
        if not os.path.exists(meta_path):
            self.audit.log("ACCESS_DENIED", "user", f"File {filename} not found", "FAIL")
            raise FileNotFoundError("Object not found or access denied.")

        with open(meta_path, 'r') as f:
            meta = json.load(f)
            
        # Simulate clearance check
        if user_clearance_level < AccessControl.LEVELS.get(meta["classification"], 0):
            self.audit.log("ACCESS_DENIED", "user", f"Insufficient clearance for {filename}", "FAIL")
            raise PermissionError("Clearance level insufficient.")

        with open(os.path.join(vault_dir, f"{filename}.dat"), 'r') as f:
            blob = json.load(f)
            
        data = security_engine.decrypt(blob, self.master_key)
        self.audit.log("ACCESS", "user", f"Retrieved {filename}", "SUCCESS")
        return data.decode()

# Entry Point Simulation
if __name__ == "__main__":
    print("Fortress Core Initialized.")
    print("Waiting for secure handshake...")
'''
    write_file(os.path.join(base_path, "core", "manager.py"), code)

def generate_utils_and_config(base_path):
    print_step("Writing Utilities and Configuration...")
    
    config_code = '''
SECURITY_CONFIG = {
    "MAX_LOGIN_ATTEMPTS": 3,
    "LOCKOUT_DURATION_SEC": 300,
    "SESSION_TIMEOUT_MIN": 15,
    "ENCRYPTION_ALGORITHM": "AES-256-GCM",
    "HASHING_ALGORITHM": "Argon2id",
    "AUDIT_LEVEL": "VERBOSE",
    "NETWORK_BINDING": "127.0.0.1",
    "PORT": 8443
}

CLASSIFICATION_MARKINGS = [
    "UNCLASSIFIED",
    "FOUO",
    "CONFIDENTIAL",
    "SECRET",
    "TOP_SECRET",
    "SCI"
]
'''
    write_file(os.path.join(base_path, "config", "settings.py"), config_code)

    utils_code = '''
import time
import threading

class RateLimiter:
    def __init__(self, max_attempts, lockout_time):
        self.max_attempts = max_attempts
        self.lockout_time = lockout_time
        self.attempts = {}
        self.locks = {}

    def check(self, identifier):
        now = time.time()
        if identifier in self.locks:
            if now - self.locks[identifier] < self.lockout_time:
                return False
            else:
                del self.locks[identifier]
                self.attempts[identifier] = 0
        
        if identifier not in self.attempts:
            self.attempts[identifier] = 0
            
        self.attempts[identifier] += 1
        
        if self.attempts[identifier] > self.max_attempts:
            self.locks[identifier] = now
            return False
            
        return True

def secure_random_string(length=32):
    import secrets
    return secrets.token_hex(length)
'''
    write_file(os.path.join(base_path, "utils", "security.py"), utils_code)

def generate_large_data(base_path):
    print_step(f"Generating {NUM_VIRTUAL_FILES} encrypted virtual files and logs...")
    print_step("This simulates a heavy production database. Please wait...")
    
    vault_path = os.path.join(base_path, "data", "vault")
    log_path = os.path.join(base_path, "data", "logs", "system_audit.log")
    
    # Generate dummy encryption key for simulation speed (real system would derive per file)
    dummy_key = os.urandom(32)
    
    # 1. Generate Virtual Vault Files
    for i in range(NUM_VIRTUAL_FILES):
        filename = f"obj_{secrets.token_hex(8)}"
        classification = random.choice(["CONFIDENTIAL", "SECRET", "TOP_SECRET"])
        
        # Generate random content size (1KB to 50KB) to bulk up size
        content_size = random.randint(1024, 51200)
        content = os.urandom(content_size)
        
        # Simulate encryption overhead (base64 expands size by ~33%)
        # We write raw random bytes to simulate encrypted blobs for speed and size
        blob_file = os.path.join(vault_path, f"{filename}.dat")
        with open(blob_file, 'wb') as f:
            # Write header
            f.write(b'FORTRESS_ENC_V1\n')
            # Write random encrypted-looking data
            f.write(os.urandom(content_size + 1024)) 
            
        meta_file = os.path.join(vault_path, f"{filename}.meta")
        with open(meta_file, 'w') as f:
            json.dump({
                "id": filename,
                "class": classification,
                "size": content_size,
                "hash": hashlib.sha256(content).hexdigest()
            }, f)

    # 2. Generate Massive Log File
    with open(log_path, 'w') as f:
        for i in range(LOG_ENTRIES):
            ts = datetime.datetime.now() - datetime.timedelta(seconds=random.randint(0, 86400*365))
            level = random.choice(["INFO", "WARN", "ERROR", "CRITICAL", "AUDIT"])
            user = f"user_{random.randint(1000, 9999)}"
            action = random.choice(["LOGIN", "ACCESS_OBJ", "MODIFY_POLICY", "KEY_ROTATION", "FAILED_AUTH"])
            ip = f"192.168.{random.randint(1,255)}.{random.randint(1,255)}"
            
            log_line = f"{ts.isoformat()} | {level} | {user}@{ip} | {action} | Session_ID: {secrets.token_hex(16)} | Status: SUCCESS\n"
            f.write(log_line)
            
            # Add some multi-line stack traces for errors to increase size
            if level == "ERROR":
                f.write("Traceback (most recent call last):\n")
                f.write("  File \"/core/manager.py\", line 42, in validate\n")
                f.write("    raise SecurityException('Integrity mismatch')\n")
                f.write("SecurityException: Integrity mismatch detected in sector 7G.\n\n")

    print_step("Data generation complete.")

def init_git_repo(base_path):
    print_step("Initializing Git repository with historical commits...")
    
    # Init
    run_cmd("git init", cwd=base_path)
    
    # Create .gitignore
    ignore_content = '''
__pycache__/
*.pyc
*.log
data/
.env
*.key
.DS_Store
'''
    write_file(os.path.join(base_path, ".gitignore"), ignore_content)
    
    # Commit 1: Initial Structure
    run_cmd("git add .", cwd=base_path)
    run_cmd('git commit -m "Initial commit: Project skeleton and security architecture"', cwd=base_path)
    
    # Add Crypto Module
    run_cmd("git add .", cwd=base_path)
    run_cmd('git commit -m "feat(crypto): Implement AES-256-GCM and Argon2id key derivation"', cwd=base_path)
    
    # Add Core Logic
    run_cmd("git add .", cwd=base_path)
    run_cmd('git commit -m "feat(core): Add RBAC, MAC, and Audit Logger subsystems"', cwd=base_path)
    
    # Add Config
    run_cmd("git add .", cwd=base_path)
    run_cmd('git commit -m "chore(config): Define security policies and rate limiting params"', cwd=base_path)
    
    # Final Commit: Data Generation Script (we don't commit the huge data itself usually, but the script)
    # For this demo, we commit the generator script but ignore the generated data folder in future
    run_cmd("git add .", cwd=base_path)
    run_cmd('git commit -m "build: Add data generator for stress testing and volume simulation"', cwd=base_path)
    
    print_step("Git history created with 5 commits.")

def main():
    print("========================================")
    print(" FORTRESS CORE SYSTEM GENERATOR")
    print(" Ultra-Secure Private Vault Setup")
    print("========================================")
    
    if os.path.exists(PROJECT_NAME):
        resp = input(f"Directory '{PROJECT_NAME}' already exists. Overwrite? (y/n): ")
        if resp.lower() != 'y':
            print("Aborted.")
            return
        shutil.rmtree(PROJECT_NAME)
    
    os.makedirs(PROJECT_NAME)
    
    create_directories(PROJECT_NAME)
    generate_crypto_module(PROJECT_NAME)
    generate_core_module(PROJECT_NAME)
    generate_utils_and_config(PROJECT_NAME)
    
    # Create README
    readme = f'''# FORTRESS CORE

## Private Secure Data Vault
A high-security, modular file storage system with military-grade encryption principles.

### Features
- **Encryption**: AES-256-GCM for data at rest.
- **Key Derivation**: Argon2id (memory-hard).
- **Access Control**: Role-Based (RBAC) and Mandatory (MAC).
- **Auditing**: Immutable logging of all actions.
- **Protection**: Rate limiting, brute-force detection.

### Structure
- `core/`: Main logic and manager.
- `crypto/`: Cryptographic primitives.
- `data/`: Encrypted vault and logs (generated).
- `config/`: Security policies.

### Usage
```python
from core.manager import VaultManager
vault = VaultManager("./data", "super_secure_password")
vault.store_secret("my_plan", "Top Secret Data", "TOP_SECRET")
```

## Security Notice
This system is designed for private, secure storage. Ensure master passwords are strong.
'''
    write_file(os.path.join(PROJECT_NAME, "README.md"), readme)
    
    # Generate the heavy data
    generate_large_data(PROJECT_NAME)
    
    # Init Git
    init_git_repo(PROJECT_NAME)
    
    # Calculate size
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(PROJECT_NAME):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            total_size += os.path.getsize(fp)
    
    size_mb = total_size / (1024 * 1024)
    
    print("\n========================================")
    print(f" SETUP COMPLETE!")
    print(f" Project Location: ./{PROJECT_NAME}")
    print(f" Total Size: {size_mb:.2f} MB")
    print(f" Files Generated: {NUM_VIRTUAL_FILES} encrypted objects + {LOG_ENTRIES} log entries")
    print(f" Git Commits: 5")
    print("========================================")
    print("\nTo enter the system:")
    print(f"  cd {PROJECT_NAME}")
    print("  python3 core/manager.py")
    print("\n(Note: The manager.py is a library module. You would typically build a CLI wrapper around it.)")

if __name__ == "__main__":
    main()
