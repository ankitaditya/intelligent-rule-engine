import { useLocalRuntime, type ChatModelAdapter, type ChatModelRunOptions } from "@assistant-ui/react";
import { useRef, useMemo } from "react";
import { API_BASE_URL } from "../../api/apiClient";

interface RecordResult {
  index: number;
  record_id: string;
  text: string;
  expected_category: string | null;
  predicted_category: string | null;
  matched: boolean;
}

interface InvestigationRuntimeOptions {
  mismatchedRecords: RecordResult[];
  categoryMetrics?: any[];
  onAnalysisReceived?: (analysis: string) => void;
}

function createInvestigationAdapter(
  optionsRef: React.RefObject<InvestigationRuntimeOptions>
): ChatModelAdapter {
  return {
    async run({ messages, abortSignal }: ChatModelRunOptions) {
      const opts = optionsRef.current;
      const lastUserMessage = [...messages].reverse().find((m) => m.role === "user");

      if (!lastUserMessage) {
        return {
          content: [{ type: "text" as const, text: "Ask me about the evaluation results — I can help investigate mismatches and suggest rule improvements." }],
        };
      }

      const userText = lastUserMessage.content
        .filter((p): p is { type: "text"; text: string } => p.type === "text")
        .map((p) => p.text)
        .join("\n");

      const isFirstMessage = messages.filter((m) => m.role === "user").length <= 1;

      try {
        const token = localStorage.getItem("auth_token");
        const res = await fetch(`${API_BASE_URL}/api/v1/ai/investigate-rules`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            ...(token ? { Authorization: `Bearer ${token}` } : {}),
          },
          body: JSON.stringify({
            mismatched_records: opts.mismatchedRecords.slice(0, 30).map((r) => ({
              text: r.text,
              expected_category: r.expected_category,
              predicted_category: r.predicted_category,
            })),
            category_metrics: opts.categoryMetrics,
            user_question: isFirstMessage ? undefined : userText,
          }),
          signal: abortSignal,
        });

        const data = await res.json();

        if (!data.success) {
          return {
            content: [{ type: "text" as const, text: `❌ **Error:** ${data.error || "Investigation failed"}` }],
            status: { type: "incomplete" as const, reason: "error" as const },
          };
        }

        if (opts.onAnalysisReceived && data.analysis) {
          opts.onAnalysisReceived(data.analysis);
        }

        return {
          content: [{ type: "text" as const, text: data.analysis || "No analysis available." }],
        };
      } catch (err) {
        if (abortSignal.aborted) {
          return {
            content: [{ type: "text" as const, text: "Investigation cancelled." }],
            status: { type: "incomplete" as const, reason: "cancelled" as const },
          };
        }
        const message = err instanceof Error ? err.message : "Unknown error";
        return {
          content: [{ type: "text" as const, text: `❌ **Error:** ${message}` }],
          status: { type: "incomplete" as const, reason: "error" as const },
        };
      }
    },
  };
}

export function useInvestigationRuntime(options: InvestigationRuntimeOptions) {
  const optionsRef = useRef(options);
  optionsRef.current = options;

  const adapter = useMemo(() => createInvestigationAdapter(optionsRef), []);

  const runtime = useLocalRuntime(adapter, {
    initialMessages: [],
  });

  return runtime;
}
