# Model Testing Directory

This directory contains all files related to comprehensive Bedrock model testing.

## Directory Structure

```
model-testing/
├── scripts/          # Test scripts and utilities
├── results/          # JSON test results
├── reports/          # Markdown reports and documentation
└── logs/            # Log files and status files
```

## Contents

### Scripts (`scripts/`)
- `test_all_models.py` - Initial test for recommended models
- `test_all_available_models.py` - Comprehensive test for all models
- `list_all_bedrock_models.py` - List all available Bedrock models
- `generate_model_test_report.py` - Generate markdown reports from results
- `test_all_models_thorough.py` - Thorough test with improved parsing
- `analyze_model_results.py` - In-depth analysis of test results
- `check_test_status.py` - Check status of running tests
- `monitor_test_completion.sh` - Monitor script (bash)
- `auto_monitor_test.py` - Automatic monitoring script
- `check_monitor_status.sh` - Monitor status checker
- `monitor_thorough_test.py` - Monitor for thorough test

### Results (`results/`)
- `bedrock_model_test_results_*.json` - Initial test results
- `test_*.json` - Various test result files
- `comprehensive_model_test_results.json` - Comprehensive test (250 tests)
- `thorough_all_models_results.json` - Thorough test with improved parsing (510 tests)

### Reports (`reports/`)
- `MODEL_TEST_RESULTS.md` - Initial test results summary
- `INITIAL_MODEL_TEST_REPORT.md` - Initial detailed report
- `COMPREHENSIVE_MODEL_TEST_REPORT.md` - Comprehensive test report
- `THOROUGH_MODEL_TEST_REPORT.md` - Thorough test report (most complete)
- `MODEL_ANALYSIS_REPORT.md` - In-depth analysis report
- `BEDROCK_MODELS_TESTING_GUIDE.md` - Testing guide and documentation
- `COMPREHENSIVE_MODEL_TESTING_SUMMARY.md` - Summary of testing process
- `THOROUGH_TESTING_IN_PROGRESS.md` - Status documentation

### Logs (`logs/`)
- `*.log` - Test execution logs
- `*.pid` - Process ID files
- `*.txt` - Status and notification files

## Quick Start

### Run a Test
```bash
# Test all models with all use cases
python model-testing/scripts/test_all_models_thorough.py --region us-west-2 --use-case all

# Test specific use case
python model-testing/scripts/test_all_models_thorough.py --region us-west-2 --use-case supervisor
```

### Generate Reports
```bash
# Generate detailed report
python model-testing/scripts/generate_model_test_report.py model-testing/results/thorough_all_models_results.json --output model-testing/reports/REPORT.md

# Generate analysis
python model-testing/scripts/analyze_model_results.py model-testing/results/thorough_all_models_results.json --output model-testing/reports/ANALYSIS.md
```

### List Available Models
```bash
python model-testing/scripts/list_all_bedrock_models.py --region us-west-2
```

## Key Findings

### Most Complete Report
See `reports/THOROUGH_MODEL_TEST_REPORT.md` for the most comprehensive analysis with:
- All 102 models tested
- All 5 use cases (Supervisor, Metadata, SQL Generation, SQL Authorization, Visualization)
- Detailed API endpoints, inputs, and outputs
- Performance metrics
- Recommendations

### Successful Models
34 models work for all 5 use cases, including:
- All Mistral models (now working after parsing fixes)
- Claude models (Haiku, Sonnet variants)
- Qwen models
- Google Gemma models
- And more...

## Notes

- All scripts use improved parsing that handles multiple response formats
- Mistral models were fixed - they work correctly now
- Test results include full API payloads and responses for debugging
- See individual reports for detailed analysis
