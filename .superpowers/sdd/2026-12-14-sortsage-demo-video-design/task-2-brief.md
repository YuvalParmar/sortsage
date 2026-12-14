# Task 2: Build Compositions (Scenes 1-7)

**Base Commit:** a34fbdf (feat: init video project)

## Interfaces
- Produces: `window.__timelines["scene-X"]` for each scene
- Consumed by: index.html root composition

## Steps

### Step 1: Create scene compositions
Implement scenes 1-7 using storyboard from video/README.md:
- Scene 1: Problem (0:00-0:25) - split screen showing conflicting advice
- Scene 2: Our Approach (0:25-0:40) - animated agent architecture
- Scene 3: Tech Demo - Frontend Demo (0:40-1:20) - screen recording upload demo
- Scene 4: Tech Demo - Natural Language (1:20-1:45) - chat interface demo
- Scene 5: Impact (1:45-2:10) - animated infographic
- Scene 6: Why Us (2:10-2:30) - comparison table
- Scene 7: CTA (2:30-2:45) - end screen

Expected: 7 composition files created with proper timing

### Step 2: Integrate into root index.html
Update root composition to host all scenes with proper timing

### Step 3: Verify
Run: `npx hyperframes check --json`
Expected: No errors

### Step 4: Commit
```bash
git add video/sortsage-video/compositions video/sortsage-video/index.html
git commit -m "feat: add video scene compositions"
```