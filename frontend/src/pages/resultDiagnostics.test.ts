import { describe, expect, it } from 'vitest';
import { diagnosticSections, failurePreview } from './resultDiagnostics';

describe('result diagnostics', () => {
  it('prefers pytest stdout over exit-code preview', () => {
    expect(
      failurePreview({
        actual: 'exit code 1',
        stdout: `FF                                                                       [100%]
=================================== FAILURES ===================================
FAILED tests/test_math_utils.py::test_clamp_keeps_in_range - assert 1 == 5`,
      }),
    ).toBe('FAILED tests/test_math_utils.py::test_clamp_keeps_in_range - assert 1 == 5');
  });

  it('shows stdout as output when stderr is empty', () => {
    expect(
      diagnosticSections({
        stdout: 'FAILED tests/test_math_utils.py::test_clamp_keeps_in_range - assert 1 == 5',
        changed_files: ['pkg/math_utils.py'],
      }),
    ).toEqual([
      {
        label: 'Output',
        value: 'FAILED tests/test_math_utils.py::test_clamp_keeps_in_range - assert 1 == 5',
        tone: 'error',
      },
      {
        label: 'Changed files',
        value: 'pkg/math_utils.py',
        tone: 'neutral',
      },
    ]);
  });
});
