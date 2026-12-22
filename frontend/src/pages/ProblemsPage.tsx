import { displayProblemName } from '../problemNames';
import { useQuery } from '@tanstack/react-query';
import { useState, useMemo, useEffect } from 'react';
import { createPortal } from 'react-dom';
import { SuiteLink as Link } from '../components/SuiteLink';
import { useSuite } from '../useSuite';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkBreaks from 'remark-breaks';
import { PythonCodeBlock } from '../components/PythonCodeBlock';
import {
    CheckCircle,
    XCircle,
    AlertTriangle,
    Search,
    Filter,
    ChevronDown,
    ChevronRight,
    Target,
    TrendingUp,
    Users,
    ExternalLink,
    Clipboard,
    Check,
    X
} from 'lucide-react';
import { api } from '../api';
import type { ProblemStats, Result } from '../api';
import {
    normalizedScoreTextClass,
    scoreFillClass,
    scoreTextClass,
} from '../components/scoreTone';
import { diagnosticSections, failurePreview } from './resultDiagnostics';
import { modelNameAlias, modelNameWithVariant } from '../components/modelVariant';
import { FailureReasonChip } from '../components/FailureReasonChip';
import { failureReason, isInfrastructureFailure, type FailureReason } from '../components/failureReason';

// Interface for coding test case metadata
interface TestCaseDetail {
    name: string;
    input: string;
    expected: string;
    all_expected?: string; // All acceptable answers (newline-separated)
    actual: string | null;
    passed: boolean;
    score: number;
    error: string | null;
    stdout?: string | null;
    changed_files?: string[] | null;
}

// Extract Python code block from a response, if present
function extractPythonCodeBlock(response: string): string | null {
    // Match ```python or ``` followed by code and closing ```
    const pythonBlockRegex = /```python\s*\n([\s\S]*?)```/;
    const genericBlockRegex = /```\s*\n([\s\S]*?)```/;

    const pythonMatch = response.match(pythonBlockRegex);
    if (pythonMatch) {
        return pythonMatch[1].trim();
    }

    // Fallback to generic code block if no python-specific block is found
    const genericMatch = response.match(genericBlockRegex);
    if (genericMatch) {
        return genericMatch[1].trim();
    }

    return null;
}



// Parse the metadata JSON to get test case details
function parseTestCaseDetails(metadata: string | null): TestCaseDetail[] | null {
    if (!metadata) return null;
    try {
        const parsed = JSON.parse(metadata);
        // Handle direct array (coding problems)
        if (Array.isArray(parsed)) {
            return parsed as TestCaseDetail[];
        }
        // Handle wrapped object (QA problems: { test_case_details_list: [...] })
        if (parsed.test_case_details_list && Array.isArray(parsed.test_case_details_list)) {
            // Convert QA/Coding format to unified TestCaseDetail format
            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            return parsed.test_case_details_list.map((tc: any) => ({
                name: tc.case_name || tc.name || 'Test Case',
                input: tc.input,
                expected: tc.expected,
                all_expected: tc.all_expected || tc.expected,
                actual: tc.actual,
                passed: tc.passed,
                score: tc.score !== undefined ? tc.score : (tc.passed ? 1 : 0),
                error: tc.error || null,
                stdout: tc.stdout || null,
                changed_files: tc.changed_files || null
            }));
        }
        return null;
    } catch {
        return null;
    }
}

// For QA problems: compare expected answers against actual response
function computeQADiff(expected: string, actual: string): {
    items: { expected: string; actual: string | null; passed: boolean }[]
} {
    // Expected can have multiple acceptable answers per line (separated by newlines)
    // Each line group represents one answer
    const expectedLines = expected.trim().split('\n').map(l => l.trim()).filter(l => l);
    const actualLines = actual.trim().split('\n').map(l => l.trim()).filter(l => l);

    const items: { expected: string; actual: string | null; passed: boolean }[] = [];

    for (let i = 0; i < Math.max(expectedLines.length, actualLines.length); i++) {
        const expLine = expectedLines[i] || '';
        const actLine = actualLines[i] || null;

        // Check if they match (case-insensitive, normalize whitespace)
        const matches = actLine !== null &&
            expLine.toLowerCase().replace(/\s+/g, ' ').trim() ===
            actLine.toLowerCase().replace(/\s+/g, ' ').trim();

        items.push({
            expected: expLine,
            actual: actLine,
            passed: matches
        });
    }

    return { items };
}

// Generate a Google search URL for verifying a test case answer
function generateGoogleSearchUrl(problemStatement: string, input: string, expected: string, actual?: string): string {
    // Construct a comprehensive query with problem context
    let query = `${problemStatement}\n\nInput: ${input}\nExpected output: ${expected}`;
    if (actual) {
        query += `\n\nWe expected '${expected}' but got '${actual}'. Is our expected answer correct?`;
    } else {
        query += `\n\nWhat should be the correct output?`;
    }
    // Truncate if too long (URLs have limits around 2000 chars, but we leave room for encoding)
    const truncatedQuery = query.length > 1500 ? query.substring(0, 1500) + '...' : query;
    // Use udm=50 for Google AI search mode
    return `https://www.google.com/search?q=${encodeURIComponent(truncatedQuery)}&udm=50`;
}

// Generate context for clipboard copy
function generateClipboardContext(problemStatement: string, input: string, expected: string, actual?: string): string {
    return `### Problem Context

${problemStatement}

### Test Case
**Input:**
${input}

**Expected:**
${expected}

${actual ? `**Actual:**\n${actual}` : ''}
`;
}

function CopyButton({ text, className }: { text: string, className?: string }) {
    const [copied, setCopied] = useState(false);

    const handleCopy = (e: React.MouseEvent) => {
        e.stopPropagation();
        navigator.clipboard.writeText(text);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    const defaultClass = 'text-surface-400 hover:text-surface-200';
    const activeClass = copied ? 'text-green-400' : (className || defaultClass);

    return (
        <button
            onClick={handleCopy}
            className={`transition-colors ${activeClass}`}
            title="Copy context to clipboard"
        >
            {copied ? <Check className="w-3.5 h-3.5" /> : <Clipboard className="w-3.5 h-3.5" />}
        </button>
    );
}

// Component for rendering coding problem test case results
function CodingTestCaseResults({ testCases, problemStatement }: { testCases: TestCaseDetail[]; problemStatement?: string }) {
    const failedCases = testCases.filter(tc => !tc.passed);
    const passedCount = testCases.length - failedCases.length;

    return (
        <div className="space-y-2">
            <div className="text-xs text-surface-400 mb-2">
                {passedCount}/{testCases.length} test cases passed
            </div>
            {failedCases.map((tc, idx) => (
                <div key={idx} className="bg-surface-900 rounded border border-surface-700 overflow-hidden">
                    <div className="px-2 py-1 bg-surface-800/50 text-xs text-surface-400 flex justify-between items-center">
                        <span>{tc.name}</span>
                        <div className="flex items-center gap-2">
                            <span className="text-red-400">Failed</span>
                            <a
                                href={generateGoogleSearchUrl(problemStatement || 'Unknown problem', tc.input, tc.expected, tc.actual || undefined)}
                                target="_blank"
                                rel="noopener noreferrer"
                                onClick={(e) => e.stopPropagation()}
                                className="text-blue-400 hover:text-blue-300 transition-colors"
                                title="Search Google for expected answer"
                            >
                                <ExternalLink className="w-3.5 h-3.5" />
                            </a>
                            <CopyButton
                                text={generateClipboardContext(problemStatement || 'Unknown problem', tc.input, tc.expected, tc.actual || undefined)}
                                className="text-blue-400 hover:text-blue-300"
                            />
                        </div>
                    </div>
                    <div className="p-2 space-y-1 text-xs font-mono">
                        <div>
                            <span className="text-surface-500">Input:</span>{' '}
                            <span className="text-surface-300 whitespace-pre-wrap block mt-1">{tc.input}</span>
                        </div>
                        <div>
                            <span className="text-surface-500">Expected:</span>{' '}
                            {/* Show all acceptable answers if available */}
                            {(() => {
                                const allExpected = tc.all_expected || tc.expected;
                                const answers = allExpected.split('\n').map((a: string) => a.trim()).filter((a: string) => a);
                                if (answers.length > 1) {
                                    return (
                                        <div className="mt-1 ml-4">
                                            {answers.map((answer: string, ansIdx: number) => (
                                                <div key={ansIdx} className="text-green-300">
                                                    • {answer}
                                                </div>
                                            ))}
                                        </div>
                                    );
                                }
                                return <span className="text-green-300">{answers[0] || tc.expected}</span>;
                            })()}
                        </div>
                        <div>
                            <span className="text-surface-500">Got:</span>{' '}
                            <span className="result-inline-error">{failurePreview(tc) || tc.actual || 'null'}</span>
                        </div>
                        {diagnosticSections(tc).map((section) => (
                            <div key={section.label} className={`text-xs mt-1 whitespace-pre-wrap ${section.tone === 'error' ? 'text-red-400' : 'text-surface-300'}`}>
                                <span className="text-surface-500">{section.label}:</span>{' '}
                                {section.value}
                            </div>
                        ))}
                    </div>
                </div>
            ))}
            {failedCases.length === 0 && (
                <div className="text-green-400 text-sm">All test cases passed!</div>
            )}
        </div>
    );
}

// Component for rendering QA/writing problem diff results
function QADiffResults({ expected, actual }: { expected: string; actual: string }) {
    const { items } = computeQADiff(expected, actual);
    const failedItems = items.filter(item => !item.passed && item.actual !== null);

    if (failedItems.length === 0 && items.every(i => i.passed)) {
        return <span className="text-green-300">{actual}</span>;
    }

    return (
        <div className="space-y-1">
            {items.map((item, idx) => (
                <div key={idx} className="flex gap-2 text-xs font-mono">
                    <span className="text-surface-500 w-6">{idx + 1}.</span>
                    {item.passed ? (
                        <span className="text-green-300">{item.actual}</span>
                    ) : (
                        <div className="flex-1">
                            {item.actual !== null ? (
                                <span className="result-inline-error">{item.actual}</span>
                            ) : (
                                <span className="text-surface-500 italic">missing</span>
                            )}
                            <span className="text-surface-500 mx-2">expected:</span>
                            <span className="text-green-300">{item.expected}</span>
                        </div>
                    )}
                </div>
            ))}
        </div>
    );
}

// Smart response display based on problem type - with tab switcher for coding
function SmartResponseDisplay({
    result,
    problemType,
    expected,
    problemStatement,
    preparsedTestCases,
    preparsedReason,
}: {
    result: Result & { model_name: string };
    problemType: string;
    expected: string;
    problemStatement?: string;
    preparsedTestCases?: TestCaseDetail[] | null;
    preparsedReason?: FailureReason | null;
}) {
    const [viewMode, setViewMode] = useState<'tests' | 'code'>('tests');
    const reason = preparsedReason !== undefined ? preparsedReason : resultFailureReason(result);
    const emptyNote = reason ? ` — ${reason.label}` : '';

    // Try to parse test case details from metadata (works for both coding and QA)
    const testCases = preparsedTestCases !== undefined ? preparsedTestCases : parseTestCaseDetails(result.metadata);

    // For coding problems: show tab switcher between test cases and code
    if (problemType === 'coding') {
        const hasTestCases = testCases && testCases.length > 0;
        const hasCode = !!result.response;

        return (
            <div className="space-y-2">
                {/* Tab Switcher */}
                {(hasTestCases || hasCode) && (
                    <div className="flex gap-1 border-b border-surface-700 pb-2">
                        <button
                            onClick={() => setViewMode('tests')}
                            className={`px-2 py-1 text-xs rounded-t transition-colors ${viewMode === 'tests'
                                ? 'bg-surface-700 text-surface-100 font-medium'
                                : 'text-surface-400 hover:text-surface-200 hover:bg-surface-800'
                                }`}
                        >
                            Test Cases
                        </button>
                        <button
                            onClick={() => setViewMode('code')}
                            className={`px-2 py-1 text-xs rounded-t transition-colors ${viewMode === 'code'
                                ? 'bg-surface-700 text-surface-100 font-medium'
                                : 'text-surface-400 hover:text-surface-200 hover:bg-surface-800'
                                }`}
                        >
                            Code Output
                        </button>
                    </div>
                )}

                {/* Content based on view mode */}
                {viewMode === 'tests' ? (
                    <>
                        {hasTestCases ? (
                            <CodingTestCaseResults testCases={testCases!} problemStatement={problemStatement} />
                        ) : result.error_message ? (
                            <pre className="whitespace-pre-wrap text-red-300 text-xs">
                                {result.error_message}
                            </pre>
                        ) : (
                            <span className="text-surface-500 text-xs italic">No test results</span>
                        )}
                    </>
                ) : (
                    <div className="max-h-96 overflow-y-auto rounded border border-surface-700">
                        {result.response ? (
                            <PythonCodeBlock
                                theme="oneDark"
                                customStyle={{
                                    margin: 0,
                                    padding: '0.75rem',
                                    fontSize: '0.75rem',
                                    borderRadius: '0.375rem',
                                    background: 'transparent',
                                    fontFamily: 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace',
                                }}
                                codeTagProps={{
                                    style: {
                                        fontFamily: 'ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace',
                                    }
                                }}
                                showLineNumbers={false}
                            >
                                {extractPythonCodeBlock(result.response) || result.response}
                            </PythonCodeBlock>
                        ) : (
                            <div className="p-3 text-surface-500 italic text-xs" title={reason?.detail}>No code output{emptyNote}</div>
                        )}
                    </div>
                )}
            </div>
        );
    }

    // For QA/writing problems: use test case display if available (from separate test case runs)
    if ((problemType === 'qa' || problemType === 'writing') && testCases && testCases.length > 0) {
        return <CodingTestCaseResults testCases={testCases} problemStatement={problemStatement} />;
    }

    // Fallback for QA/writing: show error message if present
    if ((problemType === 'qa' || problemType === 'writing') && result.error_message) {
        return (
            <pre className="whitespace-pre-wrap text-surface-300 text-xs">
                {result.error_message}
            </pre>
        );
    }

    // Fallback: compare response against expected using line diff
    if (expected && result.response) {
        return <QADiffResults expected={expected} actual={result.response} />;
    }

    // Last fallback: just show the response
    return (
        <pre className="whitespace-pre-wrap text-surface-300 text-xs">
            {result.response || <span className="text-surface-500 italic" title={reason?.detail}>No response{emptyNote}</span>}
        </pre>
    );
}

interface ResultTestSummary {
    passed: number;
    total: number;
}

function resultFailureReason(result: Result): FailureReason | null {
    return failureReason({
        passed: result.passed,
        response: result.response,
        errorMessage: result.error_message,
        metadata: result.metadata,
        outputTokens: result.output_tokens ?? result.completion_tokens,
        executionTime: result.execution_time,
    });
}

function ScoreBar({ score, maxScore = 100 }: { score: number; maxScore?: number }) {
    const percentage = (score / maxScore) * 100;

    return (
        <div className="w-full h-1.5 bg-surface-700 rounded-full overflow-hidden">
            <div className={`h-full ${scoreFillClass(score)} rounded-full`} style={{ width: `${percentage}%` }} />
        </div>
    );
}

function DifficultyBadge({ passRate }: { passRate: number }) {
    if (passRate === 0) {
        return (
            <span className="badge badge-error inline-flex items-center gap-1">
                <AlertTriangle className="w-3 h-3" />
                Unsolved
            </span>
        );
    }
    if (passRate <= 25) {
        return (
            <span className="badge badge-error inline-flex items-center">
                Hard
            </span>
        );
    }
    if (passRate <= 50) {
        return (
            <span className="badge badge-warning inline-flex items-center">
                Medium
            </span>
        );
    }
    if (passRate <= 75) {
        return (
            <span className="badge badge-info inline-flex items-center">
                Easy
            </span>
        );
    }
    return (
        <span className="badge badge-success inline-flex items-center">
            Trivial
        </span>
    );
}

type ModelRunFilter = 'all' | 'wrong' | 'errors' | 'passed';

function ModelRunFilterButton({
    active,
    count,
    label,
    onClick,
}: {
    active: boolean;
    count: number;
    label: string;
    onClick: () => void;
}) {
    return (
        <button
            type="button"
            onClick={onClick}
            className={`rounded-md px-2.5 py-1 text-xs transition-colors ${active
                ? 'bg-surface-700 text-surface-100'
                : 'text-surface-400 hover:bg-surface-800 hover:text-surface-200'
                }`}
        >
            {label} <span className="font-mono text-[10px] text-surface-500">{count}</span>
        </button>
    );
}

function ProblemDetailModal({
    problem,
    history,
    onClose
}: {
    problem: ProblemStats;
    history: (Result & { model_name: string; run_date: string })[];
    onClose: () => void;
}) {
    const [leftViewMode, setLeftViewMode] = useState<'problem' | 'tests'>('tests');
    const [runFilter, setRunFilter] = useState<ModelRunFilter>('all');
    const [visibleLimit, setVisibleLimit] = useState(30);

    // Handle Escape key to close modal
    useEffect(() => {
        const handleKeyDown = (e: KeyboardEvent) => {
            if (e.key === 'Escape') {
                onClose();
            }
        };
        document.addEventListener('keydown', handleKeyDown);
        return () => document.removeEventListener('keydown', handleKeyDown);
    }, [onClose]);

    const parsedAttempts = useMemo(() => {
        return history.map(result => {
            const testCases = parseTestCaseDetails(result.metadata);
            const reason = resultFailureReason(result);
            const runError = isInfrastructureFailure(reason);
            let testSummary: ResultTestSummary | null = null;
            if (testCases && testCases.length > 0) {
                testSummary = {
                    passed: testCases.filter(tc => tc.passed).length,
                    total: testCases.length,
                };
            } else if (result.error_message) {
                const match = result.error_message.match(/Passed (\d+)\/(\d+)/);
                if (match) {
                    testSummary = {
                        passed: Number.parseInt(match[1], 10),
                        total: Number.parseInt(match[2], 10),
                    };
                }
            }
            return {
                result,
                testCases,
                testSummary,
                reason,
                runError,
                modelLabel: modelNameWithVariant(result.model_name, result.metadata),
                sortName: modelNameAlias(result.model_name),
            };
        }).sort((a, b) => {
            const aGroup = a.result.passed ? 2 : a.runError ? 1 : 0;
            const bGroup = b.result.passed ? 2 : b.runError ? 1 : 0;
            if (aGroup !== bGroup) return aGroup - bGroup;
            if (a.result.score !== b.result.score) return a.result.score - b.result.score;
            return a.sortName.localeCompare(b.sortName);
        });
    }, [history]);
    const allAttempts = useMemo(() => parsedAttempts.map(item => item.result), [parsedAttempts]);

    // Extract problem prompt (description) from history
    const problemPrompt = useMemo(() => {
        const sampleResult = history.find(r => r.prompt);
        return sampleResult?.prompt || null;
    }, [history]);

    const { passedCount, errorCount, wrongCount } = useMemo(() => {
        let passed = 0;
        let errors = 0;
        for (const item of parsedAttempts) {
            if (item.result.passed) passed++;
            else if (item.runError) errors++;
        }
        return { passedCount: passed, errorCount: errors, wrongCount: parsedAttempts.length - passed - errors };
    }, [parsedAttempts]);
    const visibleAttempts = useMemo(() => {
        if (runFilter === 'passed') return parsedAttempts.filter(item => item.result.passed);
        if (runFilter === 'errors') return parsedAttempts.filter(item => item.runError);
        if (runFilter === 'wrong') {
            return parsedAttempts.filter(item => !item.result.passed && !item.runError);
        }
        return parsedAttempts;
    }, [parsedAttempts, runFilter]);
    const renderedAttempts = useMemo(
        () => visibleAttempts.slice(0, visibleLimit),
        [visibleAttempts, visibleLimit],
    );

    // Get test cases for the left panel
    const testCasesForLeftPanel = useMemo(() => {
        return parsedAttempts.find(item => item.testCases && item.testCases.length > 0)?.testCases ?? null;
    }, [parsedAttempts]);

    // Aggregate test case results across all attempts to show per-test-case pass/fail counts
    const testCaseStats = useMemo(() => {
        const stats = new Map<string, { passed: number; failed: number; total: number }>();

        for (const { testCases } of parsedAttempts) {
            if (!testCases) continue;

            for (const tc of testCases) {
                const existing = stats.get(tc.name) || { passed: 0, failed: 0, total: 0 };
                existing.total++;
                if (tc.passed) {
                    existing.passed++;
                } else {
                    existing.failed++;
                }
                stats.set(tc.name, existing);
            }
        }

        return stats;
    }, [parsedAttempts]);

    const modalContent = (
        <div
            className="fixed inset-0 flex items-center justify-center bg-black/70 p-2 sm:p-4"
            style={{ zIndex: 9999 }}
            onClick={(e) => {
                if (e.target === e.currentTarget) onClose();
            }}
        >
            <div
                className="flex h-[96dvh] w-full max-w-[1500px] flex-col overflow-hidden rounded-lg border border-surface-700 bg-surface-900 shadow-2xl sm:h-[92dvh]"
                onClick={(e) => e.stopPropagation()}
            >
                {/* Header */}
                <div className="flex flex-shrink-0 items-start justify-between gap-3 border-b border-surface-700 p-3 sm:p-4">
                    <div className="flex min-w-0 flex-col gap-2 lg:flex-row lg:items-center lg:gap-6">
                        <div className="min-w-0">
                            <h2 className="break-words font-display text-lg font-bold sm:text-xl">{displayProblemName(problem.problem_name)}</h2>
                            <p className="text-sm text-surface-400">
                                {problem.problem_type} / {problem.category}
                                {testCasesForLeftPanel && ` / ${testCasesForLeftPanel.length} test cases`}
                                {` / ${allAttempts.length} model runs`}
                            </p>
                        </div>
                        <div className="flex flex-wrap items-center gap-2 text-xs sm:gap-3">
                            <DifficultyBadge passRate={problem.pass_rate} />
                            <span className={`text-sm font-mono ${scoreTextClass(problem.pass_rate)}`}>
                                {passedCount}/{allAttempts.length} full passes
                            </span>
                            <span className="text-surface-500">/</span>
                            <span className={`text-sm font-mono ${scoreTextClass(problem.avg_score)}`}>
                                {problem.avg_score.toFixed(1)}% avg test score
                            </span>
                        </div>
                    </div>
                    <button
                        onClick={onClose}
                        className="shrink-0 rounded-lg p-2 text-surface-400 transition-colors hover:bg-surface-800 hover:text-surface-200"
                        aria-label="Close question details"
                        title="Close"
                    >
                        <X className="h-5 w-5" />
                    </button>
                </div>

                {/* Split Content */}
                <div className="flex flex-1 flex-col overflow-y-auto lg:flex-row lg:overflow-hidden">
                    {/* Left Panel - Problem Description / Test Cases */}
                    <div className="flex min-h-[45vh] w-full flex-col border-b border-surface-700 lg:min-h-0 lg:w-1/2 lg:border-b-0 lg:border-r lg:overflow-hidden">
                        {/* Tab Switcher for Left Panel */}
                        <div className="p-3 bg-surface-800/50 border-b border-surface-700 flex-shrink-0 flex items-center justify-between">
                            <div className="flex gap-1">
                                <button
                                    onClick={() => setLeftViewMode('problem')}
                                    className={`px-3 py-1 text-xs rounded transition-colors flex items-center gap-1.5 ${leftViewMode === 'problem'
                                        ? 'bg-surface-700 text-surface-100 font-medium'
                                        : 'text-surface-400 hover:text-surface-200 hover:bg-surface-800'
                                        }`}
                                >
                                    <Target className="w-3 h-3" />
                                    Full Prompt
                                </button>
                                <button
                                    onClick={() => setLeftViewMode('tests')}
                                    className={`px-3 py-1 text-xs rounded transition-colors ${leftViewMode === 'tests'
                                        ? 'bg-surface-700 text-surface-100 font-medium'
                                        : 'text-surface-400 hover:text-surface-200 hover:bg-surface-800'
                                        }`}
                                >
                                    Test Cases
                                    {testCasesForLeftPanel && (
                                        <span className="ml-1 text-surface-500">({testCasesForLeftPanel.length})</span>
                                    )}
                                </button>
                            </div>
                        </div>

                        <div className="flex-1 overflow-y-auto p-4">
                            {leftViewMode === 'problem' ? (
                                // Show problem description (prompt) rendered as markdown
                                <div className="prose prose-invert prose-sm max-w-none">
                                    {problemPrompt ? (
                                        <div className="markdown-content text-surface-300">
                                            <ReactMarkdown
                                                remarkPlugins={[remarkGfm, remarkBreaks]}
                                                components={{
                                                    // Style code blocks
                                                    code: ({ className, children, ...props }) => {
                                                        const isInline = !className;
                                                        return isInline ? (
                                                            <code className="bg-surface-800 px-1.5 py-0.5 rounded text-xs font-mono text-brand-300" {...props}>
                                                                {children}
                                                            </code>
                                                        ) : (
                                                            <code className={`${className} block bg-surface-900 p-3 rounded border border-surface-700 text-xs font-mono overflow-x-auto`} {...props}>
                                                                {children}
                                                            </code>
                                                        );
                                                    },
                                                    // Style pre blocks
                                                    pre: ({ children }) => (
                                                        <pre className="bg-surface-900 p-3 rounded border border-surface-700 overflow-x-auto my-2">
                                                            {children}
                                                        </pre>
                                                    ),
                                                    // Style headings
                                                    h1: ({ children }) => <h1 className="text-xl font-bold text-surface-100 mb-3 mt-4">{children}</h1>,
                                                    h2: ({ children }) => <h2 className="text-lg font-semibold text-surface-200 mb-2 mt-3">{children}</h2>,
                                                    h3: ({ children }) => <h3 className="text-base font-medium text-surface-200 mb-2 mt-2">{children}</h3>,
                                                    // Style paragraphs
                                                    p: ({ children }) => <p className="text-surface-300 text-sm mb-2 leading-relaxed">{children}</p>,
                                                    // Style lists
                                                    ul: ({ children }) => <ul className="list-disc list-inside text-surface-300 text-sm mb-2 space-y-1">{children}</ul>,
                                                    ol: ({ children }) => <ol className="list-decimal list-inside text-surface-300 text-sm mb-2 space-y-1">{children}</ol>,
                                                    li: ({ children }) => <li className="text-surface-300">{children}</li>,
                                                    // Style strong/em
                                                    strong: ({ children }) => <strong className="font-semibold text-surface-200">{children}</strong>,
                                                    em: ({ children }) => <em className="italic text-surface-300">{children}</em>,
                                                }}
                                            >
                                                {problemPrompt}
                                            </ReactMarkdown>
                                        </div>
                                    ) : (
                                        <div className="text-surface-500 italic text-sm">
                                            Problem description not available
                                        </div>
                                    )}
                                </div>
                            ) : (
                                // Show test cases
                                <>
                                    {(problem.problem_type === 'coding' || problem.problem_type === 'qa' || problem.problem_type === 'writing') ? (
                                        (() => {
                                            if (testCasesForLeftPanel && testCasesForLeftPanel.length > 0) {
                                                const totalTests = testCasesForLeftPanel.length;

                                                return (
                                                    <div className="space-y-2">
                                                        <div className="mb-3 flex items-center justify-between">
                                                            <div>
                                                                <h3 className="text-sm font-semibold text-surface-200">
                                                                    Test Cases
                                                                </h3>
                                                                <p className="text-xs text-surface-500">
                                                                    {totalTests} cases graded independently per model run
                                                                </p>
                                                            </div>
                                                        </div>
                                                        {testCasesForLeftPanel.map((tc, idx) => {
                                                            const stats = testCaseStats.get(tc.name);
                                                            const casePassRate = stats && stats.total > 0
                                                                ? (stats.passed / stats.total) * 100
                                                                : null;

                                                            return (
                                                                <div key={idx} className="overflow-hidden rounded-lg border border-surface-700 bg-surface-950/60">
                                                                    <div className="flex items-center justify-between gap-3 border-b border-surface-800 bg-surface-800/40 px-3 py-2">
                                                                        <span className="text-xs font-semibold text-surface-300">
                                                                            Case {idx + 1} of {totalTests}
                                                                            {tc.name && tc.name !== `Test ${idx + 1}` ? ` / ${tc.name}` : ''}
                                                                        </span>
                                                                        {stats && (
                                                                            <span className={`font-mono text-xs ${scoreTextClass(casePassRate ?? 0)}`}>
                                                                                {stats.passed}/{stats.total} graded runs passed
                                                                            </span>
                                                                        )}
                                                                    </div>
                                                                    <div className="space-y-3 p-3">
                                                                        <div>
                                                                            <div className="mb-1 text-[10px] font-semibold uppercase text-surface-500">Input</div>
                                                                            <div className="whitespace-pre-wrap text-sm leading-relaxed text-surface-200">{tc.input}</div>
                                                                        </div>
                                                                        <div className="flex items-end justify-between gap-3">
                                                                            <div className="min-w-0">
                                                                                <div className="mb-1 text-[10px] font-semibold uppercase text-surface-500">Expected</div>
                                                                                <div className="whitespace-pre-wrap font-mono text-xs text-green-300">
                                                                                    {tc.all_expected || tc.expected}
                                                                                </div>
                                                                            </div>
                                                                            <div className="flex shrink-0 items-center gap-2">
                                                                                <a
                                                                                    href={generateGoogleSearchUrl(problemPrompt || problem.problem_name, tc.input, tc.expected)}
                                                                                    target="_blank"
                                                                                    rel="noopener noreferrer"
                                                                                    onClick={(e) => e.stopPropagation()}
                                                                                    className="text-blue-400 transition-colors hover:text-blue-300"
                                                                                    title="Search for expected answer"
                                                                                >
                                                                                    <ExternalLink className="h-3.5 w-3.5" />
                                                                                </a>
                                                                                <CopyButton
                                                                                    text={generateClipboardContext(problemPrompt || problem.problem_name, tc.input, tc.expected)}
                                                                                    className="text-blue-400 hover:text-blue-300"
                                                                                />
                                                                            </div>
                                                                        </div>
                                                                    </div>
                                                                </div>
                                                            );
                                                        })}
                                                    </div>
                                                );
                                            }

                                            // Fallback: show the expected output or solution code
                                            return (
                                                <div className="bg-surface-800/50 border border-surface-700 rounded-lg p-4">
                                                    <div className="text-xs text-surface-500 mb-2">
                                                        {problem.problem_type === 'coding' ? 'Reference Solution:' : 'Expected Output:'}
                                                    </div>
                                                    <pre className="whitespace-pre-wrap text-surface-300 font-mono text-xs">
                                                        {problem.expected || 'Test cases are evaluated at runtime'}
                                                    </pre>
                                                </div>
                                            );
                                        })()
                                    ) : (
                                        // For other problem types: show expected output
                                        <div className="bg-green-500/10 border border-green-500/30 rounded-lg p-4 h-full">
                                            <pre className="whitespace-pre-wrap text-green-300 font-mono text-sm">
                                                {problem.expected || 'Expected output varies by test case (see error messages)'}
                                            </pre>
                                        </div>
                                    )}
                                </>
                            )}
                        </div>
                    </div>

                    {/* Right Panel - Model Responses */}
                    <div className="flex min-h-[45vh] w-full flex-col lg:min-h-0 lg:w-1/2 lg:overflow-hidden">
                        <div className="flex-shrink-0 space-y-2 border-b border-surface-700 bg-surface-800/50 p-3">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                                <h3 className="flex items-center gap-2 text-sm font-semibold text-surface-300">
                                    <Users className="h-4 w-4" />
                                    Model Runs
                                </h3>
                                <div className="flex flex-wrap items-center gap-3 text-xs">
                                    <span className="flex items-center gap-1 text-green-400">
                                        <CheckCircle className="h-3 w-3" />
                                        {passedCount} passed all cases
                                    </span>
                                    <span className="flex items-center gap-1 text-red-400">
                                        <XCircle className="h-3 w-3" />
                                        {wrongCount} wrong answers
                                    </span>
                                    {errorCount > 0 && (
                                        <span className="flex items-center gap-1 text-amber-400">
                                            <AlertTriangle className="h-3 w-3" />
                                            {errorCount} run errors
                                        </span>
                                    )}
                                </div>
                            </div>
                            <div className="flex flex-wrap gap-1" aria-label="Filter model runs">
                                <ModelRunFilterButton active={runFilter === 'all'} count={allAttempts.length} label="All" onClick={() => { setRunFilter('all'); setVisibleLimit(30); }} />
                                <ModelRunFilterButton active={runFilter === 'wrong'} count={wrongCount} label="Wrong" onClick={() => { setRunFilter('wrong'); setVisibleLimit(30); }} />
                                <ModelRunFilterButton active={runFilter === 'errors'} count={errorCount} label="Errors" onClick={() => { setRunFilter('errors'); setVisibleLimit(30); }} />
                                <ModelRunFilterButton active={runFilter === 'passed'} count={passedCount} label="Passed" onClick={() => { setRunFilter('passed'); setVisibleLimit(30); }} />
                            </div>
                        </div>
                        <div className="flex-1 overflow-y-auto p-4 space-y-3">
                            {renderedAttempts.map(({ result, testCases, testSummary, reason, runError, modelLabel }, attemptIdx) => {
                                return (
                                    <div
                                        key={`${result.model_name}-${attemptIdx}`}
                                        className={`overflow-hidden rounded-lg border ${result.passed
                                            ? 'border-green-500/30'
                                            : runError
                                                ? 'border-amber-500/40'
                                                : 'border-red-500/30'
                                            }`}
                                    >
                                        {/* Model Header */}
                                        <div className={`flex items-center justify-between gap-3 px-3 py-2 ${result.passed
                                            ? 'bg-green-500/10'
                                            : runError
                                                ? 'bg-amber-500/10'
                                                : 'bg-red-500/10'
                                            }`}>
                                            <div className="flex min-w-0 items-center gap-2">
                                                {result.passed ? (
                                                    <CheckCircle className="w-4 h-4 text-green-500" />
                                                ) : runError ? (
                                                    <AlertTriangle className="h-4 w-4 text-amber-400" />
                                                ) : (
                                                    <XCircle className="w-4 h-4 text-red-500" />
                                                )}
                                                <div className="flex min-w-0 flex-col">
                                                    <Link
                                                        to={`/runs/${result.run_slug}/results/${result.slug}`}
                                                        className="truncate text-sm font-medium hover:text-brand-400"
                                                        title={`Open ${modelLabel} result`}
                                                    >
                                                        {modelLabel}
                                                    </Link>
                                                    <span className="text-[10px] text-surface-500">{new Date(result.run_date).toLocaleDateString()} {new Date(result.run_date).toLocaleTimeString()}</span>
                                                </div>
                                            </div>
                                            <div className="flex shrink-0 items-center gap-2">
                                                {runError || reason?.kind === 'output_limit' ? (
                                                    <FailureReasonChip reason={reason} />
                                                ) : testSummary ? (
                                                    <span className={`${result.passed
                                                        ? 'status-chip-success'
                                                        : 'status-chip-error'
                                                        }`}>
                                                        {testSummary.passed}/{testSummary.total} tests passed
                                                    </span>
                                                ) : (
                                                    <FailureReasonChip reason={reason} />
                                                )}
                                                {!runError && (
                                                    <span className={`text-xs font-mono ${normalizedScoreTextClass(result.score)}`}>
                                                        {(result.score * 100).toFixed(0)}%
                                                    </span>
                                                )}
                                            </div>
                                        </div>
                                        {/* Model Response - Smart display based on problem type */}
                                        <div className="p-3 bg-surface-950 max-h-64 overflow-y-auto">
                                            <SmartResponseDisplay
                                                result={result}
                                                problemType={problem.problem_type}
                                                expected={problem.expected || ''}
                                                problemStatement={problemPrompt || problem.problem_name}
                                                preparsedTestCases={testCases}
                                                preparsedReason={reason}
                                            />
                                        </div>
                                    </div>
                                );
                            })}
                            {visibleAttempts.length > renderedAttempts.length && (
                                <div className="flex items-center justify-center gap-3 pt-2">
                                    <button
                                        type="button"
                                        onClick={() => setVisibleLimit(current => current + 30)}
                                        className="rounded-lg border border-surface-700 bg-surface-800 px-3 py-1.5 text-xs font-medium text-surface-200 hover:bg-surface-700 transition-colors"
                                    >
                                        Show 30 more ({visibleAttempts.length - renderedAttempts.length} remaining)
                                    </button>
                                    <button
                                        type="button"
                                        onClick={() => setVisibleLimit(visibleAttempts.length)}
                                        className="rounded-lg border border-surface-700 px-3 py-1.5 text-xs font-medium text-surface-400 hover:bg-surface-800 hover:text-surface-200 transition-colors"
                                    >
                                        Show all
                                    </button>
                                </div>
                            )}
                            {visibleAttempts.length === 0 && (
                                <div className="text-center text-surface-500 py-8">
                                    No model runs match this filter
                                </div>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );

    // Use portal to render modal at document body level
    return createPortal(modalContent, document.body);
}

function ProblemRow({
    problem,
    rank,
    onClick
}: {
    problem: ProblemStats;
    rank: number;
    onClick: () => void;
}) {
    return (
        <tr
            onClick={onClick}
            className="hover:bg-surface-800/50 transition-colors cursor-pointer group"
        >
            <td className="table-cell text-surface-500 font-mono text-sm">{rank}</td>
            <td className="table-cell">
                <div className="font-medium group-hover:text-brand-400 transition-colors">
                    {displayProblemName(problem.problem_name)}
                </div>
                <div className="text-xs text-surface-500 mt-0.5">
                    {problem.problem_type} / {problem.category}
                </div>
            </td>
            <td className="table-cell">
                <DifficultyBadge passRate={problem.pass_rate} />
            </td>
            <td className="table-cell">
                <div className="flex items-center gap-3">
                    <span className={`font-mono ${scoreTextClass(problem.pass_rate)}`}>
                        {problem.pass_rate.toFixed(1)}%
                    </span>
                    <div className="w-16">
                        <ScoreBar score={problem.pass_rate} />
                    </div>
                </div>
            </td>
            <td className={`table-cell font-mono ${scoreTextClass(problem.avg_score)}`}>
                {problem.avg_score.toFixed(1)}%
            </td>
            <td className="table-cell">
                <span className={`font-mono ${problem.solved_by_count === 0 ? 'text-red-400' :
                    problem.solved_by_count === problem.models_attempted ? 'text-green-400' :
                        'text-surface-300'
                    }`}>
                    {problem.solved_by_count}/{problem.models_attempted}
                </span>
            </td>
            <td className="table-cell text-surface-400 text-sm">
                {problem.total_attempts}
            </td>
        </tr>
    );
}

export default function ProblemsPage() {
    const { suite } = useSuite();
    const [searchQuery, setSearchQuery] = useState('');
    const [selectedType, setSelectedType] = useState<string>('all');
    const [selectedDifficulty, setSelectedDifficulty] = useState<string>('all');
    const [selectedProblem, setSelectedProblem] = useState<ProblemStats | null>(null);
    const [sortBy, setSortBy] = useState<'pass_rate' | 'avg_score' | 'name'>('pass_rate');
    const [sortAsc, setSortAsc] = useState(true);

    const { data: problems, isLoading, error } = useQuery({
        queryKey: ['problemStats', suite],
        queryFn: () => api.getProblemStatsSummary(suite),
    });

    const { data: problemHistory } = useQuery({
        queryKey: ['problemHistory', selectedProblem?.problem_name, suite],
        queryFn: () => api.getProblemHistory(selectedProblem!.problem_name, suite),
        enabled: !!selectedProblem,
    });

    // Get unique types for filter
    const problemTypes = useMemo(() => {
        if (!problems) return [];
        return Array.from(new Set(problems.map(p => p.problem_type))).sort();
    }, [problems]);

    // Filter and sort problems
    const filteredProblems = useMemo(() => {
        if (!problems) return [];

        const filtered = problems.filter(p => {
            const matchesSearch = searchQuery === '' ||
                displayProblemName(p.problem_name).toLowerCase().includes(searchQuery.toLowerCase()) ||
                p.category.toLowerCase().includes(searchQuery.toLowerCase());

            const matchesType = selectedType === 'all' || p.problem_type === selectedType;

            let matchesDifficulty = true;
            if (selectedDifficulty === 'unsolved') matchesDifficulty = p.pass_rate === 0;
            else if (selectedDifficulty === 'hard') matchesDifficulty = p.pass_rate > 0 && p.pass_rate <= 25;
            else if (selectedDifficulty === 'medium') matchesDifficulty = p.pass_rate > 25 && p.pass_rate <= 50;
            else if (selectedDifficulty === 'easy') matchesDifficulty = p.pass_rate > 50 && p.pass_rate <= 75;
            else if (selectedDifficulty === 'trivial') matchesDifficulty = p.pass_rate > 75;

            return matchesSearch && matchesType && matchesDifficulty;
        });

        // Sort
        filtered.sort((a, b) => {
            let cmp: number;
            if (sortBy === 'pass_rate') cmp = a.pass_rate - b.pass_rate;
            else if (sortBy === 'avg_score') cmp = a.avg_score - b.avg_score;
            else cmp = displayProblemName(a.problem_name).localeCompare(displayProblemName(b.problem_name));
            return sortAsc ? cmp : -cmp;
        });

        return filtered;
    }, [problems, searchQuery, selectedType, selectedDifficulty, sortBy, sortAsc]);

    // Summary stats
    const stats = useMemo(() => {
        if (!problems) return { total: 0, unsolved: 0, easy: 0, hard: 0 };
        return {
            total: problems.length,
            unsolved: problems.filter(p => p.pass_rate === 0).length,
            easy: problems.filter(p => p.pass_rate > 75).length,
            hard: problems.filter(p => p.pass_rate > 0 && p.pass_rate <= 25).length,
        };
    }, [problems]);

    const handleSort = (by: 'pass_rate' | 'avg_score' | 'name') => {
        if (sortBy === by) {
            setSortAsc(!sortAsc);
        } else {
            setSortBy(by);
            setSortAsc(by === 'pass_rate');
        }
    };

    if (isLoading) {
        return (
            <div className="flex items-center justify-center h-64">
                <div className="text-surface-400">Loading problems...</div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="card p-6 text-center">
                <p className="text-red-400">Failed to load problems. Is the API running?</p>
            </div>
        );
    }

    return (
        <div className="space-y-6 animate-fade-in">
            {/* Header */}
            <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                <div>
                    <h1 className="font-display text-3xl font-bold">Problem Analysis</h1>
                    <p className="text-surface-400 mt-1">
                        Per-problem performance across all models
                    </p>
                </div>
                <div className="flex items-center gap-2 text-sm text-surface-500">
                    <Target className="w-4 h-4" />
                    {stats.total} problems
                </div>
            </div>

            {/* Stats Cards */}
            <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
                <div className="card p-4">
                    <div className="flex items-center gap-2 text-surface-400 text-sm">
                        <Target className="w-4 h-4" />
                        Total Problems
                    </div>
                    <p className="text-2xl font-bold mt-1">{stats.total}</p>
                </div>
                <div className="card p-4 border-l-4 border-red-500">
                    <div className="flex items-center gap-2 text-red-400 text-sm">
                        <AlertTriangle className="w-4 h-4" />
                        Unsolved
                    </div>
                    <p className="text-2xl font-bold mt-1 text-red-400">{stats.unsolved}</p>
                </div>
                <div className="card p-4">
                    <div className="flex items-center gap-2 text-yellow-400 text-sm">
                        <TrendingUp className="w-4 h-4" />
                        Hard (≤25%)
                    </div>
                    <p className="text-2xl font-bold mt-1">{stats.hard}</p>
                </div>
                <div className="card p-4">
                    <div className="flex items-center gap-2 text-green-400 text-sm">
                        <Users className="w-4 h-4" />
                        Easy (&gt;75%)
                    </div>
                    <p className="text-2xl font-bold mt-1">{stats.easy}</p>
                </div>
            </div>

            {/* Filters */}
            <div className="card p-4">
                <div className="flex flex-wrap gap-4">
                    {/* Search */}
                    <div className="min-w-0 flex-1 sm:min-w-64">
                        <div className="relative">
                            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-surface-500" />
                            <input
                                type="text"
                                placeholder="Search problems..."
                                value={searchQuery}
                                onChange={e => setSearchQuery(e.target.value)}
                                className="w-full pl-10 pr-4 py-2 bg-surface-800 border border-surface-700 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500/50 focus:border-brand-500"
                            />
                        </div>
                    </div>

                    {/* Type Filter */}
                    <div className="flex items-center gap-2">
                        <Filter className="w-4 h-4 text-surface-500" />
                        <select
                            value={selectedType}
                            onChange={e => setSelectedType(e.target.value)}
                            className="bg-surface-800 border border-surface-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500/50"
                        >
                            <option value="all">All Types</option>
                            {problemTypes.map(t => (
                                <option key={t} value={t}>{t}</option>
                            ))}
                        </select>
                    </div>

                    {/* Difficulty Filter */}
                    <select
                        value={selectedDifficulty}
                        onChange={e => setSelectedDifficulty(e.target.value)}
                        className="bg-surface-800 border border-surface-700 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500/50"
                    >
                        <option value="all">All Difficulties</option>
                        <option value="unsolved">Unsolved (0%)</option>
                        <option value="hard">Hard (≤25%)</option>
                        <option value="medium">Medium (25-50%)</option>
                        <option value="easy">Easy (50-75%)</option>
                        <option value="trivial">Trivial (&gt;75%)</option>
                    </select>
                </div>
            </div>

            {/* Problems Table */}
            <div className="card overflow-hidden">
              <div className="overflow-x-auto">
                <table className="w-full min-w-[850px]">
                    <thead>
                        <tr className="border-b border-surface-800">
                            <th className="table-header table-cell w-12">#</th>
                            <th className="table-header table-cell">Problem</th>
                            <th className="table-header table-cell w-28">Difficulty</th>
                            <th
                                className="table-header table-cell cursor-pointer hover:text-brand-400 transition-colors"
                                onClick={() => handleSort('pass_rate')}
                            >
                                <div className="flex items-center gap-1">
                                    Pass Rate
                                    {sortBy === 'pass_rate' && (
                                        sortAsc ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3 rotate-[-90deg]" />
                                    )}
                                </div>
                            </th>
                            <th
                                className="table-header table-cell cursor-pointer hover:text-brand-400 transition-colors"
                                onClick={() => handleSort('avg_score')}
                            >
                                <div className="flex items-center gap-1">
                                    Avg Score
                                    {sortBy === 'avg_score' && (
                                        sortAsc ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3 rotate-[-90deg]" />
                                    )}
                                </div>
                            </th>
                            <th className="table-header table-cell">Solved By</th>
                            <th className="table-header table-cell">Attempts</th>
                        </tr>
                    </thead>
                    <tbody className="divide-y divide-surface-800">
                        {filteredProblems.map((problem, idx) => (
                            <ProblemRow
                                key={problem.problem_name}
                                problem={problem}
                                rank={idx + 1}
                                onClick={() => setSelectedProblem(problem)}
                            />
                        ))}
                    </tbody>
                </table>
              </div>
                {filteredProblems.length === 0 && (
                    <div className="p-8 text-center text-surface-500">
                        No problems match your filters
                    </div>
                )}
            </div>

            {/* Problem Detail Modal */}
            {selectedProblem && problemHistory && (
                <ProblemDetailModal
                    problem={selectedProblem}
                    history={problemHistory}
                    onClose={() => setSelectedProblem(null)}
                />
            )}
        </div>
    );
}
