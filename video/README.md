# SortSage Video Production Kit

**Purpose**: A complete package that any weak model (or human) can follow to produce a professional demo video in under 3 minutes.

**Estimated Production Time**: 2-3 hours for someone with basic video editing skills (CapCut, DaVinci Resolve, Premiere, or even phone editor).

---

## VIDEO SPECIFICATIONS

| Item | Requirement |
|------|-------------|
| Length | 2-3 minutes (target: 2m 45s) |
| Platform | YouTube unlisted (for submission) |
| Aspect Ratio | 16:9 (1920x1080) |
| Format | MP4 (H.264 codec) |
| File Size | Under 1GB |
| Voice | Optional (on-screen text is sufficient) |
| Music | Light, professional, non-distracting |

---

## STORYBOARD

### Scene 1: The Problem (0:00 - 0:25)

**Visual**: Split-screen showing three recycling apps with conflicting advice
- Left: "Plastic bottles? Check with App A - YES"
- Right: "Same bottle? App B says NO"
- Center: Frustrated user tossing item in wrong bin

**Text Overlay**:
```
THE PROBLEM
Recycle apps give CONFLICTING advice
```

**Voice/Narration** (optional):
> "25% of recycling is contaminated because people get confused by conflicting app advice."

---

### Scene 2: Our Approach (0:25 - 0:40)

**Visual**: Elegant animated explanation of multi-agent architecture
- Show 3 colored circles (Plastic, Metal, Organic agents) connected to central hub
- Arrows flow from user question → agents → synthesized answer

**Text Overlay**:
```
OUR SOLUTION
Multi-Agent AI that coordinates expertise
```

---

### Scene 3: Tech Demo - The Frontend (0:40 - 1:20)

**Visual**: Screen recording of SortSage app in action
1. User visits sort-sage-demo.vercel.app
2. Clicks "Upload Image" 
3. Selects test image: plastic yogurt container
4. App shows:
   - "Plastic detected: HDPE (Polymer #2)"
   - "ACCEPTED in San Francisco"
   - "Process: Reprocessed into milk jugs"
   - "Confidence: 92%"

**Text Overlay**:
```
STEP 1: Upload an item
STEP 2: Get expert advice
STEP 3: Sort with confidence
```

---

### Scene 4: Tech Demo - Natural Language (1:20 - 1:45)

**Visual**: Screen recording continuing
1. User types: "Is this aluminum can recyclable in NYC?"
2. App shows:
   - "Aluminum Agent consulted"
   - "Metal Agent consulted"
   - "ACCEPTED in New York"
   - "Process: Melted and recycled"

**Text Overlay**:
```
Just ask in plain English!
```

---

### Scene 5: Impact (1:45 - 2:10)

**Visual**: Animated infographic
- 1M users × 20% contamination reduction = 50,000 lbs diverted
- Show recycling truck filling up vs overflowing landfill

**Text Overlay**:
```
THE IMPACT
1,000,000 users = 50,000 lbs diverted from landfills
Every correct sort makes a difference
```

---

### Scene 6: Why Us (2:10 - 2:30)

**Visual**: Comparison graphic
```
APP           | SORTSage
--------------|----------
Static DB     | AGENTS UPDATE
Wrong answers | NUANCED ADVICE  
No feedback   | COMMUNITY IMPROVES
```

**Text Overlay**:
```
WHY SORTSGROUP
Multi-Agent AI ✓ | Real-Time Data ✓ | Community Learning ✓
```

---

### Scene 7: Call to Action (2:30 - 2:45)

**Visual**: Clean end screen with logo and links
- GitHub: github.com/SortSage/sortsage
- Demo: sort-sage-demo.vercel.app

**Text Overlay**:
```
SortSage
"Ask anything about recycling. Get expert answers."
Try it at sort-sage-demo.vercel.app
github.com/SortSage/sortsage
```

---

## SHOT LIST

| Scene | Shot Type | Description | Duration |
|-------|-----------|-------------|----------|
| 1 | B-roll | Confused person at recycling bin | 0:25 |
| 2 | Animation | Agent architecture diagram | 0:15 |
| 3 | Screen record | Web app demo (upload) | 0:40 |
| 4 | Screen record | Web app demo (chat) | 0:25 |
| 5 | Motion graphic | Impact numbers/calculations | 0:25 |
| 6 | Graphic | Comparison table | 0:20 |
| 7 | Static | End screen | 0:15 |

**Total**: 2:45

---

## AUDIO & MUSIC

**Voice**: Optional - if recorded, use male/female, warm, tech-savvy tone
**Music**: 
- "Inspiring Tech" - YouTube Audio Library
- "Corporate Motivation" - Free Music Archive  
- "Background Upbeat" - bensound.com (royalty-free)

---

## EDITING NOTES FOR WEAKEST MODEL

1. **Screen recording tool**: OBS Studio (free) or QuickTime (Mac) or Xbox Game Bar (Windows)
2. **Video editor**: CapCut (mobile/web, free), DaVinci Resolve (desktop, free), or iMovie
3. **Images**: Download free icons from https://www.flaticon.com/
4. **Fonts**: Use system fonts (Arial, Helvetica, or sans-serif) - avoid decorative fonts
5. **Colors**: Use project color scheme (#3B82F6 primary, #10B981 secondary)

---

## PROMPT TEMPLATE FOR VIDEO GENERATION

If using video AI tools (like Runway, Pika, Sora):

```
Generate a 2 minute 45 second corporate tech video for a startup called SortSage.
Style: Clean, professional, minimal UI demonstration.
Scenes:
1. Problem - split screen showing conflicting recycling app advice
2. Solution - animated multi-agent architecture diagram
3. Demo - screen recording of web app with image upload and natural language query
4. Impact - animated infographic showing contamination reduction
5. Why Us - comparison table with checkmarks
6. CTA - end screen with logo and website

Color scheme: Blue (#3B82F6) and Green (#10B981). Font: Sans-serif. 
Music: Light corporate background.
No voiceover needed - use on-screen text.
```

---

## SUBMISSION CHECKLIST

- [ ] File name: `sortsage-demo-2026.mp4`
- [ ] Description: "SortSage: Agentic Sorting Concierge for accurate recycling decisions"
- [ ] Tags: recycling, waste, ai, agent, sustainability, hackathon
- [ ] YouTube: Upload as unlisted, get shareable URL
- [ ] Devpost: Paste YouTube URL in video field
- [ ] Video shows working demo (no errors, smooth transitions)