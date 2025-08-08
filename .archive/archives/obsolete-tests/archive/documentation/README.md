# Documentation Validation Test Suite

This directory contains automated tests to validate the quality and organization of the Auriel AI documentation.

## 🧪 Test Overview

The test suite validates six key aspects of documentation quality:

### 1. **Link Validation** (`test_link_validation.py`)
- Validates all internal documentation links point to existing files
- Identifies broken links with file and line number
- Detects orphaned files (no incoming links)
- **Critical Test**: Yes

### 2. **Root Directory Files** (`test_root_directory_files.py`)
- Ensures fewer than 20 documentation files remain in root directory
- Categorizes files by type (essential, project plans, setup guides, etc.)
- Suggests appropriate destinations for files that should be moved
- **Critical Test**: Yes

### 3. **Code Examples** (`test_code_examples.py`)
- Validates syntax of all code blocks in documentation
- Supports: Python, JavaScript, TypeScript, JSON, YAML, SQL, Bash
- Reports syntax errors with file, line number, and error details
- **Critical Test**: No

### 4. **Navigation Structure** (`test_navigation_structure.py`)
- Validates expected documentation directory structure exists
- Checks README files contain proper navigation links
- Ensures consistent section ordering
- Verifies parent/child navigation links
- **Critical Test**: Yes

### 5. **Duplicate Content** (`test_duplicate_content.py`)
- Detects exact duplicate content across files
- Finds similar content (>85% match) that could be consolidated
- Identifies potentially redundant files (>70% overall similarity)
- **Critical Test**: No

### 6. **Manifest Validation** (`test_manifest_validation.py`)
- Validates DOCUMENTATION_MANIFEST.md operations are complete
- Checks move operations (source removed, destination exists)
- Verifies files marked for deletion are actually deleted
- Ensures new files marked for creation exist
- **Critical Test**: Yes

## 🚀 Running Tests

### Run All Tests
```bash
python tests/documentation/run_all_tests.py
```

This runs all tests and generates a comprehensive report.

### Run Individual Tests
```bash
# Check broken links
python tests/documentation/test_link_validation.py

# Check root directory
python tests/documentation/test_root_directory_files.py

# Validate code examples
python tests/documentation/test_code_examples.py

# Check navigation
python tests/documentation/test_navigation_structure.py

# Find duplicates
python tests/documentation/test_duplicate_content.py

# Validate manifest
python tests/documentation/test_manifest_validation.py
```

## 📊 Test Results

Tests return exit codes:
- `0`: Test passed
- `1`: Test failed

The test suite differentiates between:
- **Critical Tests**: Must pass for documentation to be considered valid
- **Non-Critical Tests**: Helpful for quality but not blocking

## 🔧 Requirements

Most tests require only Python 3.7+. Additional requirements:

- **Code Examples Test**:
  - `node` (for JavaScript validation)
  - `bash` (for shell script validation)
  - `pyyaml` (for YAML validation): `pip install pyyaml`

## 📈 Continuous Integration

Add to your CI/CD pipeline:

```yaml
# Example GitHub Actions
- name: Validate Documentation
  run: |
    cd ${{ github.workspace }}
    python tests/documentation/run_all_tests.py
```

## 🎯 Success Criteria

Documentation is considered valid when:

1. ✅ All internal links are valid
2. ✅ Root directory has <20 documentation files  
3. ✅ Navigation structure is complete
4. ✅ Manifest operations are verified
5. ⚠️  Code examples are valid (recommended)
6. ⚠️  Minimal duplicate content (recommended)

## 🛠️ Extending Tests

To add new validation tests:

1. Create a new test script in this directory
2. Follow the pattern of existing tests (return 0 for pass, 1 for fail)
3. Add the test configuration to `run_all_tests.py`
4. Update this README with test description

## 📝 Test Output

Each test provides:
- Summary pass/fail status
- Detailed error listings
- Specific recommendations for fixes
- File paths and line numbers for issues

The comprehensive test runner saves a report to `test_report.txt` for review.