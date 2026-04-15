/**
 * Scenario definitions for the Psyche playground demo.
 *
 * Rules (from AGENTS.md §4.3):
 * - Each response must be 2–4 sentences, written from the trait's perspective
 * - Fear responses must identify specific risks and name them
 * - Honesty responses must identify what information is missing — never fake certainty
 * - Creativity responses must propose an unexpected third option
 * - Courage acknowledges risk and proceeds anyway; Confidence doesn't acknowledge doubt
 * - Synthesis must reference at least 3 agents by name and give a concrete recommendation
 * - Every scenario must have responses for ALL 5 agents + synthesis
 */

import type { TraitName } from "./config";

export interface Scenario {
  id: string;
  label: string; // UPPERCASE, max 2 words
  title: string; // The decision question in plain language
  responses: Record<TraitName, string>;
  synthesis: string;
}

export const scenarios: Scenario[] = [
  // -----------------------------------------------------------------------
  // Scenario 1: Production deployment
  // -----------------------------------------------------------------------
  {
    id: "deploy_hotfix",
    label: "DEVOPS",
    title: "Deploy an unverified hotfix to production tonight?",
    responses: {
      fear: "This deployment carries a specific, nameable risk: cascading failure from an untested interaction between the hotfix and the payments service, which was last touched 11 days ago. An unverified fix on a live production system at 11pm removes the option to roll back gracefully if the failure manifests 20 minutes in. The risk score here is unacceptably high without a staging validation window of at least 4 hours.",
      courage:
        "The bug in production is already causing damage — inaction is not a neutral position, it is an active choice to let users fail. An imperfect fix is better than a confirmed broken state, and rollback is our safety net. Ship it, keep the on-call team awake, and reverse within 10 minutes if error rates spike.",
      honesty:
        "We don't yet know whether this hotfix resolves the root cause or patches a symptom — it has been tested against the observable failure mode, not against the underlying mechanism. What is missing is a root-cause analysis and a documented rollback time estimate. Without that data, any confidence in this deploy is manufactured.",
      creativity:
        "Rather than the binary deploy/don't-deploy, execute a canary release to 5% of traffic with automated rollback triggers if error rates exceed 0.5% above baseline — then promote to 100% only if the 15-minute canary window is clean. This captures real production signal without betting the full system on an unverified fix.",
      confidence:
        "The fix is ready, the team is standing by, rollback is prepared, and the current bug is actively burning users. Deploy it. Engineering teams that hesitate in moments like this are the ones that lose the night.",
    },
    synthesis:
      "Mirror correctly identifies the most dangerous gap: we haven't confirmed root-cause resolution, only symptom suppression. Veil's risk score is valid but overstated given rollback readiness. The concrete recommendation is Drift's canary approach — execute a 5% canary deploy with automated rollback, which closes the gap Mirror named while satisfying the urgency Spark and Anchor are right to feel. If the canary is clean for 15 minutes, promote to full traffic.",
  },

  // -----------------------------------------------------------------------
  // Scenario 2: Startup pivot
  // -----------------------------------------------------------------------
  {
    id: "startup_pivot",
    label: "STRATEGY",
    title: "Pivot from B2B SaaS to consumer app with $200k runway left?",
    responses: {
      fear: "With $200k runway — roughly 2–3 months for a lean team — a consumer pivot is a specific existential gamble: consumer acquisition costs will consume the remaining runway before reaching statistically meaningful signal. The failure mode is not 'pivot fails slowly'; it is 'runway hits zero before the new thesis can be tested'. That is irreversible.",
      courage:
        "The B2B thesis has had its chance and it is not working — staying the course with $200k is not conservative, it is slow death with extra steps. Pivoting is the only move that creates optionality. Act now while there is still fuel to burn, because the alternative is running out of runway while pretending the current path will eventually work.",
      honesty:
        "The most important data point is missing: why is B2B not working? If the problem is a sales-motion failure, pivoting to consumer solves nothing and burns remaining runway on an unproven thesis. If it is product-market fit, then the pivot is rational — but we don't have that diagnosis. We are being asked to make a bet without knowing what we're betting against.",
      creativity:
        "What if the choice is not consumer vs. B2B but a prosumer wedge — a free individual tool that creates bottom-up enterprise adoption by seeding the product inside companies one user at a time? This preserves the B2B exit potential while opening a viral consumer growth loop, and requires roughly 6 weeks of product work rather than a full pivot. The framing of the original choice is the constraint, not the market.",
      confidence:
        "Consumer is the right market, the team has the instincts for it, and $200k is enough to reach first signal if spent with discipline. Commit fully — a half-hearted pivot is worse than staying or going. Make the decision today and execute with everything.",
    },
    synthesis:
      "Mirror raises the essential question the team has not yet answered: we don't know why B2B is failing. Before any pivot, a 2-week root-cause diagnostic sprint is required — not optional. If the finding is a sales-motion failure, Drift's prosumer wedge deserves serious evaluation as it avoids binary runway risk. If it is a fundamental market mismatch, Spark and Anchor are right that committed action beats inertia. The recommendation: 2-week diagnostic sprint first, then pivot decision executed with full conviction.",
  },

  // -----------------------------------------------------------------------
  // Scenario 3: Code review merge
  // -----------------------------------------------------------------------
  {
    id: "code_review_merge",
    label: "ENGINEERING",
    title: "Merge a critical bug fix PR with only 80% test coverage?",
    responses: {
      fear: "Eighty percent coverage means 20% unknown — and in a critical bug fix, that gap is precisely where the next incident lives. The specific danger is that the fix patches a symptom and the uncovered 20% contains the actual failure path, meaning we ship a fix that looks correct until the next edge case hits production. I recommend blocking until the coverage gap is documented or closed.",
      courage:
        "This is a critical production bug causing 5% of user sessions to fail silently — every minute it stays live is active user damage. Merge it, monitor error rates, and ship a coverage improvement as a follow-up PR within 24 hours. Perfect test coverage does not exist in production emergencies; good-enough coverage with fast rollback does.",
      honesty:
        "What we don't know is which specific paths are in the uncovered 20%. If those paths include the regression scenario that triggered this bug, this merge carries hidden risk that no one has quantified. The claim that uncovered paths are 'legacy error-handling' is unverified — that's an assertion, not evidence.",
      creativity:
        "Merge the fix behind a feature flag — it is deployed but inactive. Run the uncovered 20% through a shadow-test environment in parallel for 24 hours, then flip the flag only when the shadow results are clean. This decouples deploy velocity from test completeness without forcing a choice between shipping fast and shipping safe.",
      confidence:
        "The coverage is good enough, the fix is ready, and the team knows how to respond if something breaks. Merge it. Overthinking an 80%-covered fix while users are actively failing is its own kind of risk.",
    },
    synthesis:
      "Mirror's point is the operative one: we don't know what the uncovered 20% contains — that is the actual risk variable, not the percentage itself. Drift's feature-flag approach resolves this cleanly: merge behind a flag, shadow-test the uncovered paths for 24 hours, and flip when green. This satisfies Veil's concern about unknown paths while meeting the urgency Spark and Anchor are right to feel. The flag is the escape hatch that makes the merge safe.",
  },

  // -----------------------------------------------------------------------
  // Scenario 4: Hiring
  // -----------------------------------------------------------------------
  {
    id: "hire_difficult_engineer",
    label: "HIRING",
    title: "Hire a brilliant engineer who clashed at two previous companies?",
    responses: {
      fear: "Two documented team conflicts is not a yellow flag — it is a pattern. The specific organizational risk is not the engineer themselves but the compounding effect: trust erosion that fragments team communication, disproportionate management overhead that steals 20–30% of a senior leader's week, and a departure that takes institutional knowledge with it. The cost of a bad culture hire at an early stage can set a team back six months.",
      courage:
        "Brilliant engineers who clash with mediocre or bureaucratic teams look like culture problems. Don't conflate conflict with toxicity — some of the best engineers push teams beyond their comfort zone, and that discomfort gets misread as a red flag. Hire them, set explicit expectations upfront, and manage the dynamic actively. Avoiding all friction produces fragile teams.",
      honesty:
        "We have exactly two data points and no context for either conflict. Were these personality clashes, ethical disagreements, process frustrations, or genuine misconduct? Without direct reference calls to those teams — not the hiring manager, the actual teammates — we are pattern-matching on incomplete data and calling it signal.",
      creativity:
        "The question is not whether to hire them but in what structure. An embedded role inside a small, high-trust pod of two or three — rather than a cross-functional team of twelve — surfaces their strengths while limiting the friction surface area. The organizational structure could be the solution, not the veto. Design the role around the person, not the other way around.",
      confidence:
        "Top talent with a strong track record is rare, and this person is exceptional. Hire them with a clear 90-day expectations document, pair them with a team lead who can manage the dynamic, and trust that a capable team can handle professional friction. Avoiding all difficult hires produces mediocre teams.",
    },
    synthesis:
      "Mirror identifies the critical gap: the reference process is insufficient — we need direct calls to former teammates, not just hiring managers. If those calls reveal ethical or trust violations, Veil's concern dominates and this is a no-hire. If they reveal strong-personality friction with mismatched environments, Drift's structural suggestion is the right path: design a small high-trust pod that limits friction surface area. Spark and Anchor are correct that the bar for rejection should be evidence, not pattern-matching — but that evidence must be gathered before the offer goes out.",
  },
];

export default scenarios;
