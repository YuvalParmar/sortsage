# Arbiter Hacks V1 Demo Video Script

**Target:** Arbiter Hacks V1 (Rethinking Waste Track)  
**Recording Tool:** CleanShot X (for sponsor prize eligibility)  
**Format:** MP4, 1080p, 2-3 minutes

---

## Scene Breakdown

### 1. Hook (0:00-0:10)
**Visual:** SortSage logo animation → Homepage
**Voiceover:** "SortSage. Ask anything about recycling. Get expert answers."

---

### 2. Problem (0:10-0:30)
**Visual:** Recycling bin with confusing label overlays
**Voiceover:** "68% of recycling contamination comes from consumer confusion. Current apps give wrong answers, outdated rules, or don't work."

---

### 3. Solution (0:30-1:30)

#### 3a. Image Analysis Demo
**Visual:** Click upload → drag plastic bottle photo → analyze
**Voiceover:** "Upload a photo. Our YOLOv8 computer vision identifies the material in under 500ms."
- Show loading state
- Result: "Plastic (PET #1) — Accepted in San Francisco"
- Highlight: CV confidence 79% | AI confidence 85%

#### 3b. Natural Language Q&A Demo
**Visual:** Chat interface → type "Can I recycle pizza boxes in Seattle?"
**Voiceover:** "Or just ask. No photo needed."
- Show agent chips: "organic_agent consulted"
- Show answer with citation toggle
- Expand "View Sources" → municipal document citations

#### 3c. RAG-Powered Answers
**Visual:** Toggle "Use RAG" → ask "What plastics does SF accept?"
**Voiceover:** "Cited responses from actual municipal documents."
- Show 3-5 citations with similarity scores

---

### 4. Impact (1:30-1:50)
**Visual:** Wallet balance showing Recoins + Leaderboard
**Voiceover:** "Every correct sort earns Recoins. Community leaderboard drives engagement. 15-25% contamination reduction per user."

---

### 5. Call-to-Action (1:50-2:00)
**Visual:** Links to GitHub, Demo URL, Video
**Voiceover:** "SortSage is live at sortsage.app. Help us make recycling simple, accurate, and rewarding."

---

## Key Metrics to Show
- CV confidence: 79% for plastic bottles
- Citations: 3-5 municipal sources per RAG answer
- Wallet balance: 10-12 Recoins per correct sort
- Leaderboard: Community rankings

---

## Backup Demo Data

**Test Images:**
- `backend/tests/test_images/plastic/pet_bottle_1.jpg`

**Test Questions:**
- "Can I recycle pizza boxes in Seattle?"
- "What plastics does SF accept?"
- "Are aluminum cans accepted in NYC?"

---

## Post-Recording Checklist
- [ ] Upload to YouTube (unlisted) and Vimeo
- [ ] Add video link to Devpost submission
- [ ] Add video link to GitHub README
- [ ] Verify video plays correctly on mobile
- [ ] Add captions for accessibility