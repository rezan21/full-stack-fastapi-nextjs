"use client"

import { ActionBarPrimitive, AuiIf, useAuiState } from "@assistant-ui/react"
import { Check, Copy } from "lucide-react"
import { TooltipIconButton } from "@/components/assistant-ui/elements/tooltip-icon-button"
import { MessageFooter } from "@/components/ui/message"
import { useIsClient } from "@/hooks/use-is-client"
import { fullTime, timeLabel } from "@/lib/chat-time"

// When the message was sent, in the viewer's timezone.
function MessageTime() {
  const createdAt = useAuiState((s) => s.message.createdAt)
  const isClient = useIsClient()
  if (!isClient) return null

  return (
    <time
      dateTime={createdAt.toISOString()}
      title={fullTime(createdAt)}
      className="px-1 text-xs"
    >
      {timeLabel(createdAt)}
    </time>
  )
}

// Actions under a message.
export function MessageActionBar() {
  const isUser = useAuiState((s) => s.message.role === "user")
  const hasText = useAuiState((s) =>
    s.message.parts.some((part) => part.type === "text" && part.text !== ""),
  )
  if (!hasText) return null

  return (
    <MessageFooter className="h-6">
      <ActionBarPrimitive.Root
        hideWhenRunning={!isUser}
        className="flex items-center gap-1 text-muted-foreground opacity-0 transition-opacity focus-within:opacity-100 group-hover/message:opacity-100 group-data-[align=end]/message:flex-row-reverse pointer-coarse:opacity-100"
      >
        <TooltipIconButton tooltip="Copy" render={<ActionBarPrimitive.Copy />}>
          <AuiIf condition={(s) => s.message.isCopied}>
            <Check />
          </AuiIf>
          <AuiIf condition={(s) => !s.message.isCopied}>
            <Copy />
          </AuiIf>
        </TooltipIconButton>
        <MessageTime />
      </ActionBarPrimitive.Root>
    </MessageFooter>
  )
}
