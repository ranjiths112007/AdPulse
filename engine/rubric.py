from pydantic import BaseModel


class CreativeSignalsSchema(BaseModel):
    hook: str
    cta: str
    visual_style: str
    color_palette: str
    faces_present: bool
    product_visible: bool
    offer_type: str
    copy_tone: str
    emotion_target: str
    headline_strength: int
    visual_hierarchy_clear: bool
    estimated_audience: str


class ScoreBreakdownSchema(BaseModel):
    hook_clarity: float
    cta_strength: float
    visual_hierarchy: float
    offer_urgency: float
    emotional_resonance: float


class ScoredAdSchema(BaseModel):
    ad_id: str
    score: float
    score_breakdown: ScoreBreakdownSchema
    verdict: str


class CreativeIdeaSchema(BaseModel):
    title: str
    format: str
    rationale: str


class PortfolioReportSchema(BaseModel):
    scored_ads: list[ScoredAdSchema]
    top_performers: list[str]
    bottom_performers: list[str]
    pattern_analysis: str
    creative_ideas: list[CreativeIdeaSchema]


CREATIVE_SIGNAL_PROMPT = """
You are a senior creative strategist. Inspect the ad image and return ONLY a JSON object
with these exact keys (no markdown fences, no commentary):

{
  "hook": "Opening line or focal visual that earns attention. One sentence max.",
  "cta": "Call-to-action text or implied next step. One short phrase.",
  "visual_style": "One of: lifestyle | product-focus | ugc | testimonial | text-heavy | comparison | animated",
  "color_palette": "Dominant colors, e.g. slate + emerald + white",
  "faces_present": true or false,
  "product_visible": true or false,
  "offer_type": "One of: discount | free-trial | bundle | urgency | social-proof | no-offer",
  "copy_tone": "One of: aspirational | fear-pain | educational | humorous | direct-response | brand",
  "emotion_target": "Primary emotional trigger, e.g. curiosity, urgency, pride",
  "headline_strength": integer 1 to 5,
  "visual_hierarchy_clear": true or false,
  "estimated_audience": "Intended buyer profile. One sentence."
}

Return ONLY valid JSON.
""".strip()


PORTFOLIO_SCORING_PROMPT = """
You are a performance creative director reviewing structured ad signals for one brand.

SCORING RUBRIC (10 points total):
  - Hook clarity        (0-3.0 pts): Vague = 0, sharp and specific = 3.0
  - CTA strength        (0-2.5 pts): Missing = 0, direct action prompt = 2.5
  - Visual hierarchy    (0-2.0 pts): Cluttered = 0, scannable focal order = 2.0
  - Offer urgency       (0-1.5 pts): No offer = 0.5, clear time/value hook = 1.5
  - Emotional resonance (0-1.0 pt):  Flat = 0, distinct emotional pull = 1.0

Return ONLY a JSON object with these exact keys (no markdown fences, no commentary):

{
  "scored_ads": [
    {
      "ad_id": "ad_1",
      "score": 8.0,
      "score_breakdown": {
        "hook_clarity": 2.5,
        "cta_strength": 2.0,
        "visual_hierarchy": 2.0,
        "offer_urgency": 1.0,
        "emotional_resonance": 0.5
      },
      "verdict": "One concise sentence explaining the score."
    }
  ],
  "top_performers": ["ad_3", "ad_4"],
  "bottom_performers": [],
  "pattern_analysis": "3-4 concrete sentences on what separates top creatives from weaker ones in this set.",
  "creative_ideas": [
    {
      "title": "Short concept title",
      "format": "Carousel | Video | Static image",
      "rationale": "Grounded in the observed gaps and winners. 1-2 sentences."
    }
  ]
}

Be specific to the submitted brand. Keep each input's exact ad_id in scored_ads, top_performers, and bottom_performers. Include 3 to 5 creative_ideas.
""".strip()
