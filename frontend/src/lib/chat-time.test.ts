import { describe, expect, test } from "bun:test"
import { dayKey, dayLabel, fullTime, timeLabel } from "@/lib/chat-time"

const LONDON = { timeZone: "Europe/London", locale: "en-US" }
const NEW_YORK = { timeZone: "America/New_York", locale: "en-US" }
const TOKYO = { timeZone: "Asia/Tokyo", locale: "en-US" }

describe("dayKey", () => {
  test("names the calendar day a moment falls on in the given timezone", () => {
    const late = new Date("2026-07-01T23:30:00Z")

    expect(dayKey(late, { timeZone: "UTC" })).toBe("2026-07-01")
    expect(dayKey(late, NEW_YORK)).toBe("2026-07-01")
    expect(dayKey(late, TOKYO)).toBe("2026-07-02")
  })
})

describe("timeLabel", () => {
  test("shows the time of day in the given timezone", () => {
    const sent = new Date("2026-07-01T13:05:00Z")

    expect(timeLabel(sent, LONDON)).toMatch(/^2:05\sPM$/)
    expect(timeLabel(sent, NEW_YORK)).toMatch(/^9:05\sAM$/)
  })
})

describe("fullTime", () => {
  test("gives the weekday, the date and the time", () => {
    const sent = new Date("2026-07-01T13:05:00Z")

    expect(fullTime(sent, LONDON)).toMatch(
      /^Wednesday, July 1, 2026 at 2:05\sPM$/,
    )
  })
})

describe("dayLabel", () => {
  const now = new Date("2026-07-03T12:00:00Z")

  test("calls the current day Today and the one before Yesterday", () => {
    expect(dayLabel(new Date("2026-07-03T00:30:00Z"), now, LONDON)).toBe(
      "Today",
    )
    expect(dayLabel(new Date("2026-07-02T22:00:00Z"), now, LONDON)).toBe(
      "Yesterday",
    )
  })

  test("names an earlier day by its date, with the year only when it is not this year", () => {
    expect(dayLabel(new Date("2026-06-29T12:00:00Z"), now, LONDON)).toBe(
      "Mon, Jun 29",
    )
    expect(dayLabel(new Date("2025-12-31T12:00:00Z"), now, LONDON)).toBe(
      "Wed, Dec 31, 2025",
    )
  })

  test("counts calendar days in the viewer's timezone, not blocks of 24 hours", () => {
    const justAfterMidnightUtc = new Date("2026-07-06T00:30:00Z")
    const justBeforeMidnightUtc = new Date("2026-07-05T23:30:00Z")

    expect(
      dayLabel(justBeforeMidnightUtc, justAfterMidnightUtc, {
        timeZone: "UTC",
        locale: "en-US",
      }),
    ).toBe("Yesterday")
    expect(
      dayLabel(justBeforeMidnightUtc, justAfterMidnightUtc, NEW_YORK),
    ).toBe("Today")
  })

  test("stays right across the day the clocks change", () => {
    const afterSpringForward = new Date("2026-03-09T05:00:00Z")

    expect(
      dayLabel(new Date("2026-03-08T07:30:00Z"), afterSpringForward, NEW_YORK),
    ).toBe("Yesterday")
    expect(
      dayLabel(new Date("2026-03-07T04:30:00Z"), afterSpringForward, NEW_YORK),
    ).toBe("Fri, Mar 6")
  })

  test("calls a moment slightly ahead of the clock Today", () => {
    expect(dayLabel(new Date("2026-07-04T00:30:00Z"), now, LONDON)).toBe(
      "Today",
    )
  })
})
