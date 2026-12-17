# HandleWork app: version 1 spec

Written 2026-12-17 from a planning interview. Items marked **(proposed)** were recommended but not yet confirmed. Each feature gets its own planning round before anything is built.

## 1. What it is

An iPhone app that gives basketball players AI feedback on their moves from a video filmed with one camera facing them, plus a quiz that recommends what to work on.

- **Players:** middle school, high school, college and adults; beginner to advanced.
- **First users:** the owner and invited testers, with good access to high school and college players.
- **Owner:** one person, new to app development, 5 to 6 hours each weekday for the next month (read as per day, to confirm).

## 2. Decisions

| Topic | Decision |
|---|---|
| Platform | Native iPhone app, React Native with Expo, TypeScript **(toolkit proposed)** |
| Test phones | iPhone 12 (speed floor) and iPhone 16 |
| Building from Windows | Expo EAS cloud builds first; a Mac mini only if that fails |
| Video analysis | On the phone. Video does not leave it |
| Ball model | A freely usable model, starting with YOLOX (Apache-2.0). Code stays private |
| Fallback | If YOLOX is not working on the iPhone by 2026-12-23, YOLO for private testing only |
| Moves | Crossover, jab step, pump fake. Crossover first |
| Feedback | Phone measures, rules judge, live AI writes the coaching |
| AI video judging | A side experiment on the owner's own clips |
| Quiz | The owner's rules pick positions, styles and moves; AI explains them |
| AI service | AWS Bedrock through a Lambda function. Final model chosen at the coaching planning round |
| Training and testing | JupyterHub until the owner says otherwise |
| Subscriptions | Not in version 1 |

## 3. Version 1 features

Each is done only when every box is checked on a real phone.

### 3.1 Video analysis

- [ ] A player can record in the app or pick a clip **(proposed)**
- [ ] Ball and body pose are detected on the phone for the whole clip
- [ ] The player watches the clip back with ball and body drawn on it **(proposed)**
- [ ] Analysis of a clip of agreed length finishes within an agreed time on the iPhone 12 (both set after the phone test)
- [ ] An unusable video gives a clear message, not a wrong result

### 3.2 Move checks

Starting checks, from the owner's notes:

| Move | Checks |
|---|---|
| Crossover | Hips change level; split stance with weight on the front leg; ball goes below the knee |
| Jab step | Pivot foot; attack foot steps about 45 degrees, not wide; ball moves with the jab leg |
| Pump fake | Ball rises above the shoulders; feet stay still; body lifts; eyes go up |

- [ ] The player selects the move
- [ ] Each repetition gets pass, fix or cannot tell for each check, and jumps to that moment **(proposed)**
- [ ] Agreement with the owner's own marks is measured on clips never used for tuning, with a target agreed at that planning round
- [ ] Checks one camera cannot measure reliably are removed or reported as cannot tell. Weight distribution, eye direction and step angle are at risk

### 3.3 Live AI coaching

- [ ] Coaching is written from the check results and adds no judgment of its own
- [ ] Only measurements leave the phone
- [ ] Replies are filtered for a young audience
- [ ] If the AI is unavailable, the plain results still show
- [ ] A saved set of example results is rechecked after every prompt or model change

### 3.4 Player quiz

- [ ] Recommends positions, playing styles and moves from the owner's rules
- [ ] AI explains the result in words a 12 year old understands
- [ ] Every answer path gives a result the owner has approved
- [ ] Works with the AI unavailable

## 4. Later

Subscriptions, AI that judges video in the app, progress history, more moves, live feedback while recording, Android, public App Store release.

## 5. How it fits together

```
iPhone: video -> pose + ball model -> move rules -> results
                                                      |
                              only numbers and quiz answers
                                                      v
                        API Gateway -> Lambda -> Bedrock -> coaching text
```

The data formats between these parts are written in `docs/contracts/` and agreed before agents build against them.

## 6. Schedule

| Date | Target | Status |
|---|---|---|
| 2026-12-23 | Pose and ball models run and are timed on the iPhone 12 | **(proposed)** |
| 2027-01-08 | Testable: pick a video, see drawings, one or two crossover checks | Owner asked for early January |
| 2027-01-31 | Jab step and pump fake | **(proposed)** |

The owner's first hope was all three moves by the end of December. That was judged unlikely. Where the quiz and live coaching fall between these dates is not yet set.

## 7. Privacy and security

- Testers are not asked for names or birthdates.
- A parent's permission is needed before anyone under 18 is filmed or tries the app.
- No AWS password or key in the app. Request limits and a tester access code on the server.
- Footage is never committed to Git.
- **Before publishing:** revisit data collection and consent, including children under 13 (COPPA), the AI provider's rules on minors, and Apple's rules. Get qualified advice.
- Check the minimum age for TestFlight testers before inviting middle schoolers.

## 8. Cost

- Apple Developer Program: $99 a year.
- AWS: $100 in credits, expiring around April 2027. Alerts at $25, $50 and $75 (they warn, they do not stop spending). Start with Amazon Nova, because Claude on Bedrock may not be covered by credits.
- Expo: free tier to start.

## 9. Agents

The lead agent (Claude) coordinates and reports to the owner. Agent files are in `.claude/agents/`.

| Wave | Agents |
|---|---|
| 1 | phone-test, ball-model, quiz |
| 2 | app-shell, move-rules, ai-coaching |
| 3 | Jab step and pump fake (move-rules), video experiment (ai-coaching) |

`reviewer` checks every branch before the owner tests it. Work is merged only after the owner approves. Agents branch from `planning`.

## 10. Risks

| Risk | What we do |
|---|---|
| Models too slow on the iPhone 12 | Test first, by 2026-12-23 |
| YOLOX setup or accuracy falls short | Fallback above |
| Rules disagree with a coach's eye | Mark clips early; allow cannot tell |
| Cloud builds too slow to debug with | Mac mini |
| Owner's review and filming time limits progress | Few agents at once |

## 11. Before building starts

- [ ] Join the Apple Developer Program (approval can take days)
- [ ] Create an Expo account
- [ ] Confirm the AWS credits cover Bedrock with one test call
- [ ] Confirm the JupyterHub has a GPU, still works and may hold this footage
- [ ] Film good and bad crossover repetitions and mark them
- [ ] Approve installing the third-party skills the agent files name
- [ ] Commit and push the agent files and this spec

## 12. Open questions

- Record in the app, pick from the library, or both?
- What the results screen shows (replay with checklist is proposed)
- App look and design
- Are the hours per weekday or per week?
- Monthly spending limit for anything the credits do not cover
- Bedrock model
