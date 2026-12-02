// Maps internal topic keys (used in API responses, question bank, and
// StitchedMonster) to human-readable display names. This is the only place
// in the frontend where the conversion happens.
const TOPIC_DISPLAY_NAMES = {
  variables: 'variables', // variables -> "variables"
  data_types: 'data types', // data_types -> "data types"
  conditions: 'conditions', // conditions -> "conditions"
  loops: 'loops', // loops -> "loops"
  functions: 'functions', // functions -> "functions"
  lists: 'lists', // lists -> "lists"
}

function displayName(key) {
  // Fallback for unknown keys: replace underscores with spaces.
  return TOPIC_DISPLAY_NAMES[key] ?? String(key).replace(/_/g, ' ')
}

export default function WeakSpotsSummary({ missedTopics = [] }) {
  if (!missedTopics || missedTopics.length === 0) {
    return (
      <p className="weak-spots-summary">
        Franky stayed tiny because there were no weak spots
      </p>
    )
  }

  // Count occurrences per topic; Map preserves first-miss order.
  const counts = new Map()
  for (const topic of missedTopics) {
    counts.set(topic, (counts.get(topic) ?? 0) + 1)
  }

  const parts = [...counts.entries()].map(
    ([topic, n]) => `${displayName(topic)} (${n})`,
  )

  return (
    <p className="weak-spots-summary">
      Franky is stitched from your weak spots: {parts.join(', ')}
    </p>
  )
}
