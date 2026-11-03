"use client"

import { mono } from "@/components/assistant-ui/elements/surfaces"
import { useIsClient } from "@/hooks/use-is-client"
import { dayKey, dayLabel } from "@/lib/chat-time"

// A divider named for the day a message was sent, shown where a new day starts.
export function DayDivider({
  date,
  previous,
}: {
  date: Date
  previous?: Date
}) {
  const isClient = useIsClient()
  if (!isClient || (previous && dayKey(date) === dayKey(previous))) return null
  const label = dayLabel(date, new Date())

  return (
    <div className="flex items-center gap-3 text-muted-foreground">
      <span aria-hidden className="h-px flex-1 bg-border" />
      <span className={mono}>{label}</span>
      <span aria-hidden className="h-px flex-1 bg-border" />
    </div>
  )
}
