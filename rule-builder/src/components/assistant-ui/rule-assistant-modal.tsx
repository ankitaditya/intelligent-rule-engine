"use client";

import { BotIcon, ChevronDownIcon } from "lucide-react";
import { type FC, forwardRef } from "react";
import { AssistantModalPrimitive, AssistantRuntimeProvider } from "@assistant-ui/react";
import { Thread } from "@/components/assistant-ui/thread";
import { TooltipIconButton } from "@/components/assistant-ui/tooltip-icon-button";
import { TooltipProvider } from "@/components/ui/tooltip";
import { useRuleBuilderRuntime } from "./useRuleBuilderRuntime";
import { useTheme } from "../../hooks/useTheme";

interface RuleAssistantModalProps {
  className?: string;
  versionId?: string;
  currentRule?: string;
  onRuleGenerated?: (rule: Record<string, unknown>) => void;
}

export const RuleAssistantModal: FC<RuleAssistantModalProps> = ({
  className,
  versionId,
  currentRule,
  onRuleGenerated,
}) => {
  const runtime = useRuleBuilderRuntime({
    className,
    versionId,
    currentRule,
    onRuleGenerated,
  });

    const { colors } = useTheme();
    return (
      <AssistantRuntimeProvider runtime={runtime}>
        <TooltipProvider>
          <AssistantModalPrimitive.Root>
            <AssistantModalPrimitive.Anchor className="aui-root aui-modal-anchor fixed right-5 bottom-20 size-11">
              <AssistantModalPrimitive.Trigger asChild>
                <AssistantModalButton />
              </AssistantModalPrimitive.Trigger>
            </AssistantModalPrimitive.Anchor>
            <AssistantModalPrimitive.Content
              sideOffset={16}
              className="aui-root aui-modal-content data-[state=closed]:fade-out-0 data-[state=closed]:slide-out-to-bottom-1/2 data-[state=closed]:slide-out-to-right-1/2 data-[state=closed]:zoom-out data-[state=open]:fade-in-0 data-[state=open]:slide-in-from-bottom-1/2 data-[state=open]:slide-in-from-right-1/2 data-[state=open]:zoom-in z-50 h-[32rem] w-[45rem] overflow-clip overscroll-contain rounded-l border bg-popover p-2 text-popover-foreground shadow-md outline-none data-[state=closed]:animate-out data-[state=open]:animate-in [&>.aui-thread-root]:bg-inherit"
              style={{
                backgroundColor: colors.bgPrimary,
                color: colors.textPrimary,
                borderColor: colors.textPrimary,
              }}
            >
              <Thread />
            </AssistantModalPrimitive.Content>
          </AssistantModalPrimitive.Root>
        </TooltipProvider>
      </AssistantRuntimeProvider>
    );
  };

  type AssistantModalButtonProps = { "data-state"?: "open" | "closed" };

  const AssistantModalButton = forwardRef<
    HTMLButtonElement,
    AssistantModalButtonProps
  >(({ "data-state": state, ...rest }, ref) => {
    const tooltip = state === "open" ? "Close Rule Assistant" : "Rule Assistant";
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
        <BotIcon
          data-state={state}
          className="aui-modal-button-closed-icon absolute size-6 transition-all data-[state=closed]:rotate-0 data-[state=open]:rotate-90 data-[state=closed]:scale-100 data-[state=open]:scale-0"
          style={{ color: colors.textPrimary }}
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

  AssistantModalButton.displayName = "AssistantModalButton";

