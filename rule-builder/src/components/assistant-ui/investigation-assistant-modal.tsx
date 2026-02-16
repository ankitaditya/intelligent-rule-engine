"use client";

import { ChevronDownIcon, SearchIcon, Wrench, Loader, CheckCircle, AlertTriangle, BrainCircuit } from "lucide-react";
import { type FC, forwardRef, useState, useMemo, useCallback, useRef } from "react";
import { AssistantModalPrimitive, AssistantRuntimeProvider } from "@assistant-ui/react";
import { Thread } from "@/components/assistant-ui/thread";
import { TooltipIconButton } from "@/components/assistant-ui/tooltip-icon-button";
import { TooltipProvider } from "@/components/ui/tooltip";
import { useInvestigationRuntime } from "./useInvestigationRuntime";
import { useTheme } from "../../hooks/useTheme";
import { API_BASE_URL } from "../../api/apiClient";

interface MismatchedRecord {
  index: number;
  record_id: string;
  text: string;
  expected_category: string | null;
  predicted_category: string | null;
  matched: boolean;
}

interface RecordResult {
  index: number;
  record_id: string;
  text: string;
  expected_category: string | null;
  predicted_category: string | null;
  matched: boolean;
  rules_fired?: string[];
}

interface InvestigationAssistantModalProps {
  mismatchedRecords: MismatchedRecord[];
  allRecordResults?: RecordResult[];
  categoryMetrics?: any[];
}

// Group mismatched records by expected root category
function groupByCategory(records: MismatchedRecord[]) {
  const groups: Record<string, MismatchedRecord[]> = {};
  for (const r of records) {
    const root = (r.expected_category || "unknown").split(".")[0];
    if (!groups[root]) groups[root] = [];
    groups[root].push(r);
  }
  return groups;
}

interface TuneResult {
  class_name: string;
  version_id?: string;
}

export const InvestigationAssistantModal: FC<InvestigationAssistantModalProps> = ({
  mismatchedRecords,
  allRecordResults,
  categoryMetrics,
}) => {
  // Accumulate chat analyses for RCA-based tuning
  const chatAnalysesRef = useRef<string[]>([]);
  const [chatMessageCount, setChatMessageCount] = useState(0);

  const runtime = useInvestigationRuntime({
    mismatchedRecords,
    categoryMetrics,
    onAnalysisReceived: (analysis: string) => {
      chatAnalysesRef.current.push(analysis);
      setChatMessageCount(prev => prev + 1);
    },
  });

  const { colors } = useTheme();
  const [tuneStatus, setTuneStatus] = useState<"idle" | "loading" | "done" | "error">("idle");
  const [tuneResults, setTuneResults] = useState<TuneResult[]>([]);
  const [tuneErrors, setTuneErrors] = useState<string[]>([]);
  const [rcaTuneStatus, setRcaTuneStatus] = useState<"idle" | "tuning" | "verifying" | "done" | "error">("idle");
  const [rcaPhaseMessage, setRcaPhaseMessage] = useState("");
  const [rcaVerification, setRcaVerification] = useState<any>(null);

  const categoryGroups = useMemo(() => groupByCategory(mismatchedRecords), [mismatchedRecords]);
  const categoryCount = useMemo(() => Object.keys(categoryGroups).length, [categoryGroups]);

  const handleTuneAll = useCallback(async () => {
    setTuneStatus("loading");
    setTuneResults([]);
    setTuneErrors([]);
    try {
      const token = localStorage.getItem("auth_token");
      const res = await fetch(`${API_BASE_URL}/api/v1/ai/tune-rules`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({
          mismatched_records: mismatchedRecords.slice(0, 100).map(r => ({
            text: r.text,
            expected_category: r.expected_category,
            predicted_category: r.predicted_category,
          })),
          category_metrics: categoryMetrics,
        }),
      });
      const data = await res.json();
      if (data.success) {
        setTuneStatus("done");
        setTuneResults(data.updated_rules || []);
        setTuneErrors(data.errors || []);
      } else {
        setTuneStatus("error");
        setTuneErrors(data.errors || ["Tuning failed"]);
      }
    } catch (err) {
      setTuneStatus("error");
      setTuneErrors([err instanceof Error ? err.message : "Network error"]);
    }
  }, [mismatchedRecords, categoryMetrics]);

  const handleTuneWithRCA = useCallback(async () => {
    const analyses = chatAnalysesRef.current;
    if (analyses.length === 0) return;

    setRcaTuneStatus("tuning");
    setRcaPhaseMessage("Starting RCA tuning...");
    setRcaVerification(null);
    setTuneResults([]);
    setTuneErrors([]);
    try {
      const token = localStorage.getItem("auth_token");
      const rcaText = analyses.join("\n\n---\n\n");
      const records = (allRecordResults || mismatchedRecords).map(r => ({
        text: r.text,
        expected_category: r.expected_category,
        predicted_category: r.predicted_category,
        matched: r.matched,
      }));

      const response = await fetch(`${API_BASE_URL}/api/v1/ai/tune-rules-with-rca`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({
          rca_analysis: rcaText,
          all_records: records,
          category_metrics: categoryMetrics,
        }),
      });

      const reader = response.body?.getReader();
      if (!reader) throw new Error("No response stream");

      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        let currentEvent = "";
        for (const line of lines) {
          if (line.startsWith("event: ")) {
            currentEvent = line.slice(7).trim();
          } else if (line.startsWith("data: ") && currentEvent) {
            try {
              const data = JSON.parse(line.slice(6));
              if (currentEvent === "phase") {
                const phase = data.status as "tuning" | "verifying";
                setRcaTuneStatus(phase);
                setRcaPhaseMessage(data.message || "");
              } else if (currentEvent === "result") {
                if (data.success) {
                  setRcaTuneStatus("done");
                  setTuneResults(data.updated_rules || []);
                  setTuneErrors(data.errors || []);
                  setRcaVerification(data.verification || null);
                } else {
                  setRcaTuneStatus("error");
                  setTuneErrors(data.errors || ["RCA tuning failed"]);
                }
              }
            } catch { /* skip parse errors */ }
            currentEvent = "";
          }
        }
      }
    } catch (err) {
      setRcaTuneStatus("error");
      setTuneErrors([err instanceof Error ? err.message : "Network error"]);
    }
  }, [allRecordResults, mismatchedRecords, categoryMetrics]);

  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <TooltipProvider>
        <AssistantModalPrimitive.Root>
          <AssistantModalPrimitive.Anchor className="aui-root aui-modal-anchor fixed right-5 bottom-20 size-11">
            <AssistantModalPrimitive.Trigger asChild>
              <InvestigationModalButton />
            </AssistantModalPrimitive.Trigger>
          </AssistantModalPrimitive.Anchor>
          <AssistantModalPrimitive.Content
            sideOffset={16}
            className="aui-root aui-modal-content data-[state=closed]:fade-out-0 data-[state=closed]:slide-out-to-bottom-1/2 data-[state=closed]:slide-out-to-right-1/2 data-[state=closed]:zoom-out data-[state=open]:fade-in-0 data-[state=open]:slide-in-from-bottom-1/2 data-[state=open]:slide-in-from-right-1/2 data-[state=open]:zoom-in z-50 h-[36rem] w-[48rem] overflow-clip overscroll-contain rounded-l border bg-popover text-popover-foreground shadow-md outline-none data-[state=closed]:animate-out data-[state=open]:animate-in [&>.aui-thread-root]:bg-inherit"
            style={{
              backgroundColor: colors.bgPrimary,
              color: colors.textPrimary,
              borderColor: colors.textPrimary,
            }}
          >
            <div className="flex flex-col h-full">
              {/* Holistic Tune Panel */}
              <div
                className="px-3 py-2 border-b flex-shrink-0"
                style={{ borderColor: colors.border, backgroundColor: colors.bgSecondary }}
              >
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-xs font-semibold flex items-center gap-1.5" style={{ color: colors.textPrimary }}>
                    <Wrench size={12} /> Holistic Rule Tuner
                  </span>
                  <span className="text-xs" style={{ color: colors.textSecondary }}>
                    {mismatchedRecords.length} mismatched across {categoryCount} categories
                  </span>
                </div>

                {/* Tune buttons */}
                <div className="flex items-center gap-2 flex-wrap">
                  <button
                    disabled={tuneStatus === "loading" || rcaTuneStatus === "tuning" || rcaTuneStatus === "verifying" || mismatchedRecords.length === 0}
                    onClick={handleTuneAll}
                    className="px-3 py-1.5 rounded text-xs font-medium flex items-center gap-1.5 transition-colors disabled:opacity-50"
                    style={{
                      backgroundColor: tuneStatus === "done"
                        ? (colors.successGreen || "#22c55e") + "20"
                        : tuneStatus === "error"
                        ? (colors.errorRed || "#ef4444") + "20"
                        : colors.brandRed + "20",
                      color: tuneStatus === "done"
                        ? colors.successGreen || "#22c55e"
                        : tuneStatus === "error"
                        ? colors.errorRed || "#ef4444"
                        : colors.brandRed,
                      border: `1px solid ${colors.border}`,
                    }}
                  >
                    {tuneStatus === "loading" && <Loader size={11} className="animate-spin" />}
                    {tuneStatus === "done" && <CheckCircle size={11} />}
                    {tuneStatus === "idle" && <Wrench size={11} />}
                    {tuneStatus === "error" && <AlertTriangle size={11} />}
                    {tuneStatus === "loading"
                      ? "Tuning all rules..."
                      : tuneStatus === "done"
                      ? `Updated ${tuneResults.length} rules`
                      : `Tune All (${categoryCount} categories)`}
                  </button>

                  {chatMessageCount > 0 && (
                    <button
                      disabled={rcaTuneStatus === "tuning" || rcaTuneStatus === "verifying" || tuneStatus === "loading"}
                      onClick={handleTuneWithRCA}
                      className="px-3 py-1.5 rounded text-xs font-medium flex items-center gap-1.5 transition-colors disabled:opacity-50"
                      style={{
                        backgroundColor: rcaTuneStatus === "done"
                          ? (colors.successGreen || "#22c55e") + "20"
                          : rcaTuneStatus === "error"
                          ? (colors.errorRed || "#ef4444") + "20"
                          : (rcaTuneStatus === "verifying")
                          ? "#f59e0b20"
                          : "#8b5cf620",
                        color: rcaTuneStatus === "done"
                          ? colors.successGreen || "#22c55e"
                          : rcaTuneStatus === "error"
                          ? colors.errorRed || "#ef4444"
                          : rcaTuneStatus === "verifying"
                          ? "#f59e0b"
                          : "#8b5cf6",
                        border: `1px solid ${colors.border}`,
                      }}
                    >
                      {(rcaTuneStatus === "tuning" || rcaTuneStatus === "verifying") && <Loader size={11} className="animate-spin" />}
                      {rcaTuneStatus === "done" && <CheckCircle size={11} />}
                      {rcaTuneStatus === "idle" && <BrainCircuit size={11} />}
                      {rcaTuneStatus === "error" && <AlertTriangle size={11} />}
                      {rcaTuneStatus === "tuning"
                        ? "Tuning with RCA..."
                        : rcaTuneStatus === "verifying"
                        ? "Verifying tuned rules..."
                        : rcaTuneStatus === "done"
                        ? `RCA-tuned ${tuneResults.length} rules`
                        : `Tune with Analysis (${chatMessageCount} insights)`}
                    </button>
                  )}

                  {(tuneStatus === "done" || rcaTuneStatus === "done") && (
                    <button
                      onClick={() => { setTuneStatus("idle"); setRcaTuneStatus("idle"); setTuneResults([]); setTuneErrors([]); setRcaPhaseMessage(""); setRcaVerification(null); }}
                      className="px-2 py-1 rounded text-[10px] transition-colors"
                      style={{ color: colors.textSecondary, border: `1px solid ${colors.border}` }}
                    >
                      Reset
                    </button>
                  )}
                </div>

                {/* Results summary */}
                {tuneStatus === "done" && tuneResults.length > 0 && (
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {tuneResults.map((r) => (
                      <span
                        key={r.class_name}
                        className="px-1.5 py-0.5 rounded text-[10px]"
                        style={{
                          backgroundColor: (colors.successGreen || "#22c55e") + "15",
                          color: colors.successGreen || "#22c55e",
                        }}
                      >
                        ✓ {r.class_name} → {r.version_id}
                      </span>
                    ))}
                  </div>
                )}

                {/* Errors */}
                {tuneErrors.length > 0 && (
                  <div className="mt-1.5 space-y-0.5">
                    {tuneErrors.map((e, i) => (
                      <div
                        key={i}
                        className="text-[10px] px-1.5 py-0.5 rounded"
                        style={{
                          backgroundColor: (colors.errorRed || "#ef4444") + "10",
                          color: colors.errorRed || "#ef4444",
                        }}
                      >
                        ⚠ {e}
                      </div>
                    ))}
                  </div>
                )}

                {/* RCA Phase Status */}
                {(rcaTuneStatus === "tuning" || rcaTuneStatus === "verifying") && rcaPhaseMessage && (
                  <div
                    className="mt-1.5 text-[10px] px-2 py-1 rounded flex items-center gap-1.5"
                    style={{
                      backgroundColor: rcaTuneStatus === "verifying" ? "#f59e0b15" : "#8b5cf615",
                      color: rcaTuneStatus === "verifying" ? "#f59e0b" : "#8b5cf6",
                    }}
                  >
                    <Loader size={10} className="animate-spin" />
                    {rcaPhaseMessage}
                  </div>
                )}

                {/* Verification Results */}
                {rcaTuneStatus === "done" && rcaVerification && !rcaVerification.error && (
                  <div
                    className="mt-1.5 px-2 py-1.5 rounded text-[10px] space-y-1"
                    style={{
                      backgroundColor: (rcaVerification.improvement > 0 ? (colors.successGreen || "#22c55e") : (colors.errorRed || "#ef4444")) + "10",
                      border: `1px solid ${colors.border}`,
                    }}
                  >
                    <div className="font-semibold flex items-center gap-1" style={{ color: colors.textPrimary }}>
                      📊 Verification: {rcaVerification.before_accuracy}% → {rcaVerification.after_accuracy}%
                      <span style={{
                        color: rcaVerification.improvement > 0 ? (colors.successGreen || "#22c55e") : rcaVerification.improvement < 0 ? (colors.errorRed || "#ef4444") : colors.textSecondary,
                      }}>
                        ({rcaVerification.improvement > 0 ? "+" : ""}{rcaVerification.improvement}%)
                      </span>
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {rcaVerification.per_class?.map((pc: any) => (
                        <span
                          key={pc.category}
                          className="px-1 py-0.5 rounded"
                          style={{
                            backgroundColor: pc.delta > 0 ? (colors.successGreen || "#22c55e") + "20" : pc.delta < 0 ? (colors.errorRed || "#ef4444") + "20" : colors.bgSecondary,
                            color: pc.delta > 0 ? (colors.successGreen || "#22c55e") : pc.delta < 0 ? (colors.errorRed || "#ef4444") : colors.textSecondary,
                          }}
                        >
                          {pc.category}: {pc.before_accuracy}→{pc.after_accuracy}% ({pc.delta > 0 ? "+" : ""}{pc.delta})
                        </span>
                      ))}
                    </div>
                    {rcaVerification.sample_improvements?.length > 0 && (
                      <div style={{ color: colors.textSecondary }}>
                        ✨ {rcaVerification.sample_improvements.length} records fixed (e.g., "{rcaVerification.sample_improvements[0].before}" → "{rcaVerification.sample_improvements[0].after}")
                      </div>
                    )}
                  </div>
                )}
              </div>
              {/* Chat Thread */}
              <div className="flex-1 overflow-hidden p-2">
                <Thread />
              </div>
            </div>
          </AssistantModalPrimitive.Content>
        </AssistantModalPrimitive.Root>
      </TooltipProvider>
    </AssistantRuntimeProvider>
  );
};

type InvestigationModalButtonProps = { "data-state"?: "open" | "closed" };

const InvestigationModalButton = forwardRef<
  HTMLButtonElement,
  InvestigationModalButtonProps
>(({ "data-state": state, ...rest }, ref) => {
  const tooltip = state === "open" ? "Close Investigation Assistant" : "Investigation Assistant";
  const { colors } = useTheme();
  return (
    <TooltipIconButton
      variant="ghost"
      tooltip={tooltip}
      side="left"
      {...rest}
      className="aui-modal-button size-full rounded-full shadow transition-transform hover:scale-110 active:scale-90"
      style={{
        backgroundColor: colors.bgPrimary,
        color: colors.textPrimary,
      }}
      ref={ref}
    >
      <SearchIcon
        data-state={state}
        className="aui-modal-button-closed-icon absolute size-6 transition-all data-[state=closed]:rotate-0 data-[state=open]:rotate-90 data-[state=closed]:scale-100 data-[state=open]:scale-0"
        style={{ color: colors.brandRed }}
      />
      <ChevronDownIcon
        data-state={state}
        className="aui-modal-button-open-icon absolute size-6 transition-all data-[state=closed]:-rotate-90 data-[state=open]:rotate-0 data-[state=closed]:scale-0 data-[state=open]:scale-100"
        style={{ color: colors.textPrimary }}
      />
      <span className="aui-sr-only sr-only">{tooltip}</span>
    </TooltipIconButton>
  );
});

InvestigationModalButton.displayName = "InvestigationModalButton";
