import { useLocalRuntime, type ChatModelAdapter, type ChatModelRunOptions } from "@assistant-ui/react";
import { useRef, useMemo } from "react";

interface RuleBuilderRuntimeOptions {
  className?: string;
  versionId?: string;
  currentRule?: string;
  onRuleGenerated?: (rule: Record<string, unknown>) => void;
}

/**
 * Custom runtime adapter that wraps the existing /api/v1/ai/build-rule
 * and /api/v1/ai/refine-rule backend endpoints.
 */
function createRuleBuilderAdapter(
  optionsRef: React.RefObject<RuleBuilderRuntimeOptions>
): ChatModelAdapter {
  return {
    async run({ messages, abortSignal }: ChatModelRunOptions) {
      const opts = optionsRef.current;
      const lastUserMessage = [...messages].reverse().find((m) => m.role === "user");
      if (!lastUserMessage) {
        return { content: [{ type: "text" as const, text: "Please describe the rule you want to build." }] };
      }

      // Extract text from the user message
      const userText = lastUserMessage.content
        .filter((p): p is { type: "text"; text: string } => p.type === "text")
        .map((p) => p.text)
        .join("\n");

      // Determine if this is a refinement (has previous assistant messages with rules)
      const hasExistingRule = opts.currentRule && opts.currentRule.trim() !== "";

      try {
        let data: { success: boolean; rule?: Record<string, unknown>; explanation?: string; error?: string };

        if (hasExistingRule) {
          // Refine existing rule
          const res = await fetch("/api/v1/ai/refine-rule", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              class_name: opts.className || "unknown",
              current_rule: JSON.parse(opts.currentRule!),
              feedback: userText,
            }),
            signal: abortSignal,
          });
          data = await res.json();
        } else {
          // Build new rule
          const res = await fetch("/api/v1/ai/build-rule", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              class_name: opts.className || "unknown",
              user_prompt: userText,
              context: opts.versionId
                ? `Building rule for class: ${opts.className}, version: ${opts.versionId}`
                : undefined,
            }),
            signal: abortSignal,
          });
          data = await res.json();
        }

        if (!data.success) {
          return {
            content: [{ type: "text" as const, text: `❌ **Error:** ${data.error || "Failed to generate rule"}` }],
            status: { type: "incomplete" as const, reason: "error" as const },
          };
        }

        // Notify parent about the generated rule
        if (data.rule && opts.onRuleGenerated) {
          opts.onRuleGenerated(data.rule);
        }

        const ruleJson = JSON.stringify(data.rule, null, 2);
        const explanation = data.explanation || "Rule generated successfully.";

        return {
          content: [
            {
              type: "text" as const,
              text: `${explanation}\n\n**Generated Rule:**\n\`\`\`json\n${ruleJson}\n\`\`\`\n\nYou can refine this rule by describing changes, or click **Apply Rule** in the editor.`,
            },
          ],
        };
      } catch (err) {
        if (abortSignal.aborted) {
          return {
            content: [{ type: "text" as const, text: "Generation cancelled." }],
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

export function useRuleBuilderRuntime(options: RuleBuilderRuntimeOptions) {
  const optionsRef = useRef(options);
  optionsRef.current = options;

  const adapter = useMemo(() => createRuleBuilderAdapter(optionsRef), []);

  const runtime = useLocalRuntime(adapter, {
    initialMessages: [],
  });

  return runtime;
}
