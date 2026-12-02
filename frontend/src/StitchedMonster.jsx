/**
 * StitchedMonster.jsx
 *
 * Renders Franky — a Frankenstein-style composite SVG monster — whose body parts
 * are determined by the topics the player has answered wrong.
 *
 * Props:
 *   frankyStage   {number}  1–5  Controls overall SVG size (stage 1 = tiny, stage 5 = huge).
 *   missedTopics  {string[]}     Ordered list of topic keys from wrong answers.
 *                                Each unique key causes its body part to appear.
 *                                A key appearing more than once applies a glow effect.
 *
 * Topic → body part mapping (one distinct SVG group per topic):
 *   variables   → head
 *   data_types  → torso / body
 *   conditions  → left arm
 *   loops       → right arm
 *   functions   → left leg
 *   lists       → right leg
 *
 * Requirements: 4.2, 4.3, 15.2, 15.3, 11.2
 */

// Overall SVG size formula: stage * 60 + 20 px
// stage 1 → 80 px  (tiny)
// stage 2 → 140 px
// stage 3 → 200 px
// stage 4 → 260 px
// stage 5 → 320 px (huge)
const SIZE_FORMULA = (stage) => stage * 60 + 20;

// All SVG shapes are drawn inside a fixed viewBox of "0 0 100 160".
// The rendered size scales via the width/height attributes; the shapes
// themselves never change position or proportion.
const VIEW_BOX = '0 0 100 160';

// ─── Glow filter ────────────────────────────────────────────────────────────
// When a topic has been missed more than once, the matching body part gets a
// green glow. We define a single <filter> element (id="glow") referenced via
// filter="url(#glow)" on the group that needs it. Using an SVG filter rather
// than a CSS drop-shadow keeps the effect inside the SVG and avoids overflow
// clipping issues.
const GlowFilter = () => (
  <defs>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
      {/* feGaussianBlur spreads the source graphic to create the glow halo */}
      <feGaussianBlur stdDeviation="2.5" result="coloredBlur" />
      <feMerge>
        {/* Stack the blurred halo behind the original sharp graphic */}
        <feMergeNode in="coloredBlur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
  </defs>
);

// ─── Body part components ────────────────────────────────────────────────────
// Each component draws ONE body part inside the shared 100×160 viewBox.
// glow={true} adds filter="url(#glow)" and a tinted stroke to visually signal
// that the player missed this topic more than once.

/**
 * Head — mapped to `variables`.
 * A bolt-necked rectangular head with stitched X eyes and a flat mouth.
 */
function Head({ glow }) {
  return (
    <g
      id="head"
      filter={glow ? 'url(#glow)' : undefined}
      stroke={glow ? '#22c55e' : '#1a1a1a'}
      strokeWidth={glow ? 1.2 : 0.8}
    >
      {/* Neck bolts — classic Frankenstein detail */}
      <rect x="27" y="52" width="6" height="4" rx="1" fill="#888" />
      <rect x="67" y="52" width="6" height="4" rx="1" fill="#888" />

      {/* Main head rectangle with green skin */}
      <rect x="30" y="20" width="40" height="38" rx="5" fill="#4ade80" />

      {/* Stitch line across the forehead */}
      <line x1="34" y1="30" x2="66" y2="30" strokeDasharray="3,2" />

      {/* Left eye — X shape */}
      <line x1="39" y1="37" x2="45" y2="43" strokeWidth="1.5" />
      <line x1="45" y1="37" x2="39" y2="43" strokeWidth="1.5" />

      {/* Right eye — X shape */}
      <line x1="55" y1="37" x2="61" y2="43" strokeWidth="1.5" />
      <line x1="61" y1="37" x2="55" y2="43" strokeWidth="1.5" />

      {/* Flat stitched mouth */}
      <line x1="40" y1="52" x2="60" y2="52" strokeDasharray="3,2" strokeWidth="1.5" />
    </g>
  );
}

/**
 * Torso — mapped to `data_types`.
 * A broad rectangular torso with a stitched seam down the centre.
 */
function Torso({ glow }) {
  return (
    <g
      id="torso"
      filter={glow ? 'url(#glow)' : undefined}
      stroke={glow ? '#22c55e' : '#1a1a1a'}
      strokeWidth={glow ? 1.2 : 0.8}
    >
      {/* Main torso rectangle */}
      <rect x="30" y="58" width="40" height="45" rx="4" fill="#4ade80" />

      {/* Vertical centre stitch — represents data_types being a "core" topic */}
      <line x1="50" y1="62" x2="50" y2="99" strokeDasharray="4,3" strokeWidth="1" />

      {/* Horizontal chest stitch */}
      <line x1="34" y1="72" x2="66" y2="72" strokeDasharray="3,2" />
    </g>
  );
}

/**
 * Left arm — mapped to `conditions` (the topic of branching choices).
 * Drawn on the left side of the torso.
 */
function LeftArm({ glow }) {
  return (
    <g
      id="left-arm"
      filter={glow ? 'url(#glow)' : undefined}
      stroke={glow ? '#22c55e' : '#1a1a1a'}
      strokeWidth={glow ? 1.2 : 0.8}
    >
      {/* Upper left arm */}
      <rect x="14" y="58" width="14" height="20" rx="4" fill="#4ade80" />

      {/* Elbow stitch */}
      <line x1="16" y1="72" x2="26" y2="72" strokeDasharray="3,2" />

      {/* Forearm / lower left arm */}
      <rect x="10" y="80" width="14" height="18" rx="4" fill="#4ade80" />

      {/* Wrist stitch */}
      <line x1="12" y1="93" x2="22" y2="93" strokeDasharray="3,2" />
    </g>
  );
}

/**
 * Right arm — mapped to `loops` (repetition ↔ mirrored arm on the other side).
 */
function RightArm({ glow }) {
  return (
    <g
      id="right-arm"
      filter={glow ? 'url(#glow)' : undefined}
      stroke={glow ? '#22c55e' : '#1a1a1a'}
      strokeWidth={glow ? 1.2 : 0.8}
    >
      {/* Upper right arm */}
      <rect x="72" y="58" width="14" height="20" rx="4" fill="#4ade80" />

      {/* Elbow stitch */}
      <line x1="74" y1="72" x2="84" y2="72" strokeDasharray="3,2" />

      {/* Forearm / lower right arm */}
      <rect x="76" y="80" width="14" height="18" rx="4" fill="#4ade80" />

      {/* Wrist stitch */}
      <line x1="78" y1="93" x2="88" y2="93" strokeDasharray="3,2" />
    </g>
  );
}

/**
 * Left leg — mapped to `functions` (a function "supports" the program,
 * just as legs support the body).
 */
function LeftLeg({ glow }) {
  return (
    <g
      id="left-leg"
      filter={glow ? 'url(#glow)' : undefined}
      stroke={glow ? '#22c55e' : '#1a1a1a'}
      strokeWidth={glow ? 1.2 : 0.8}
    >
      {/* Upper left leg */}
      <rect x="30" y="105" width="16" height="22" rx="4" fill="#4ade80" />

      {/* Knee stitch */}
      <line x1="32" y1="118" x2="44" y2="118" strokeDasharray="3,2" />

      {/* Lower left leg / boot */}
      <rect x="28" y="128" width="18" height="12" rx="4" fill="#2d6a4f" />
    </g>
  );
}

/**
 * Right leg — mapped to `lists` (a list is an ordered sequence,
 * mirrored like the right leg mirrors the left).
 */
function RightLeg({ glow }) {
  return (
    <g
      id="right-leg"
      filter={glow ? 'url(#glow)' : undefined}
      stroke={glow ? '#22c55e' : '#1a1a1a'}
      strokeWidth={glow ? 1.2 : 0.8}
    >
      {/* Upper right leg */}
      <rect x="54" y="105" width="16" height="22" rx="4" fill="#4ade80" />

      {/* Knee stitch */}
      <line x1="56" y1="118" x2="68" y2="118" strokeDasharray="3,2" />

      {/* Lower right leg / boot */}
      <rect x="54" y="128" width="18" height="12" rx="4" fill="#2d6a4f" />
    </g>
  );
}

// ─── Main component ──────────────────────────────────────────────────────────

export default function StitchedMonster({ frankyStage = 1, missedTopics = [] }) {
  // Clamp stage to valid range so the component never renders at an unexpected size.
  const stage = Math.max(1, Math.min(5, frankyStage));
  const size = SIZE_FORMULA(stage);

  // Build a frequency map: { topicKey → count } from the missedTopics array.
  // This tells us:
  //   count === 0 → body part is hidden (topic never missed)
  //   count === 1 → body part shown normally
  //   count >= 2  → body part shown with glow (missed more than once)
  const topicCounts = missedTopics.reduce((acc, topic) => {
    acc[topic] = (acc[topic] || 0) + 1;
    return acc;
  }, {});

  // Helper: should this body part be shown?
  const isVisible = (topic) => (topicCounts[topic] || 0) >= 1;

  // Helper: should this body part receive the glow effect?
  // The glow signals that the player missed the same topic multiple times.
  const hasGlow = (topic) => (topicCounts[topic] || 0) >= 2;

  return (
    <svg
      width={size}
      height={size}
      viewBox={VIEW_BOX}
      aria-label={`Franky at stage ${stage}`}
      style={{ display: 'block', margin: '0 auto', overflow: 'visible' }}
    >
      {/* Define the shared glow filter used by any body part that was missed twice+ */}
      <GlowFilter />

      {/*
        Basic outline — always visible regardless of stage or missed topics.
        This is Franky's silhouette / skeleton; it appears at every stage so
        the player always sees the monster, even before any wrong answers.
      */}
      <g id="outline" opacity="0.25" stroke="#4ade80" strokeWidth="0.5" fill="none">
        {/* Ghost head outline */}
        <rect x="30" y="20" width="40" height="38" rx="5" />
        {/* Ghost torso outline */}
        <rect x="30" y="58" width="40" height="45" rx="4" />
        {/* Ghost left arm outline */}
        <rect x="14" y="58" width="14" height="38" rx="4" />
        {/* Ghost right arm outline */}
        <rect x="72" y="58" width="14" height="38" rx="4" />
        {/* Ghost left leg outline */}
        <rect x="30" y="105" width="16" height="35" rx="4" />
        {/* Ghost right leg outline */}
        <rect x="54" y="105" width="16" height="35" rx="4" />
      </g>

      {/*
        Body parts — each is rendered only when its topic appears in missedTopics.
        The glow prop is true when the same topic was missed more than once,
        causing the SVG filter="url(#glow)" to be applied to that group.
      */}

      {/* variables → head */}
      {isVisible('variables') && (
        <Head glow={hasGlow('variables')} />
      )}

      {/* data_types → torso */}
      {isVisible('data_types') && (
        <Torso glow={hasGlow('data_types')} />
      )}

      {/* conditions → left arm */}
      {isVisible('conditions') && (
        <LeftArm glow={hasGlow('conditions')} />
      )}

      {/* loops → right arm */}
      {isVisible('loops') && (
        <RightArm glow={hasGlow('loops')} />
      )}

      {/* functions → left leg */}
      {isVisible('functions') && (
        <LeftLeg glow={hasGlow('functions')} />
      )}

      {/* lists → right leg */}
      {isVisible('lists') && (
        <RightLeg glow={hasGlow('lists')} />
      )}
    </svg>
  );
}
