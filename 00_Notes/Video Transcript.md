This is a comprehensive, chronologically structured text-and-visual transcription of the video. It is designed to allow any text-only large language model to reconstruct the visual layout, code structures, interface details, and spoken explanations exactly as they appear in the video.

---

# Video Overview

* **Presenter:** Nick Saraev (host of Maker School and developer of LeftClick growth agency).
* **Topic:** Automating a YouTube channel using three AI-driven, agentic workflows built using Anthropic's **Claude Code** CLI tool within a Visual Studio Code (VS Code) environment.
* **The 3 Workflows Covered:**
  1. **AI Video Editor:** An automated pipeline that cuts silences, removes bad takes, enhances audio, color grades, and adds video transitions.
  2. **AI Outlier Detector:** A tool that scrapes high-performing "outlier" video ideas from other channels, scores them, pulls transcripts, and summarizes them in a Google Sheet.
  3. **AI Thumbnail Generator:** A workflow using MediaPipe and Gemini to analyze facial posture (yaw, pitch) and swap the presenter's face into existing thumbnail templates without losing realism.

---

# Chronological Visual & Audio Transcription

## [00:00 - 00:29] Intro: Nick's Presentation & Concept Overview
### Visual Description
The video opens with a close-up of Nick Saraev. He is a young man with dark, wavy hair, a slight mustache and beard stubble. He is wearing a dark brown/black snapback cap featuring a small rectangular white patch with a mountain graphic, and a plain black crewneck t-shirt. He speaks directly to the camera against a minimalist, matte grey wall. In the lower-right corner of the frame, a large leaf of a Monstera deliciosa plant is partially visible. 

As he begins speaking, the video cuts briefly to a screen share of Visual Studio Code (VS Code). The VS Code window displays a dark theme (resembling Tomorrow Night or One Dark). The left sidebar shows a project workspace with folders: `.dir_active`, `directives`, `execution`, `prompts`, `tests`, and files like `agents.md` and `CLAUDE.md`. The center pane is split into two halves: the left half shows Python code, and the right half shows the interactive, terminal-based Claude Code CLI.

### Dialogue
**Nick Saraev:** "Hey everyone, I'm going to show you three agentic workflows for video. The first is an end-to-end AI video editor that actually cuts up my content, mixes and masters it, and then uploads it to YouTube for me. That is what you guys are currently looking at right now—the byproduct of that flow. The second is an AI thumbnail generator; you guys are looking at the thumbnails right now before you clicked on this video. And the third is an AI outlier detector, which is how I came up with the idea for this video. So, I'm going to show you guys how to build these sorts of agentic workflows. I'm going to show you how all this stuff works, and then I'm even going to share them down below in the description for free."

---

## [00:29 - 01:57] Workflow 1: The AI Video Editor Deep Dive
### Visual Description
The screen transitions to a browser window displaying an **Excalidraw** whiteboard. Nick uses a yellow digital marker to draw highlights on the screen as he reads. 

The whiteboard contains the following text block:

> **1. AI Video Editor**
> * **Purpose:** Automatically edit talking-head videos by removing silences and enhancing quality.
> * **How it works:**
>   1. Extract audio from this video as WAV.
>   2. Run **Silero VAD** (voice activity detection) to identify speech segments.
>   3. Remove all silence gaps between speech (configurable threshold, default 0.5s).
>   4. Optionally detect "cut cut" restart phrases via **Whisper** transcription and remove mistake segments.
>   5. Apply audio enhancement chain: highpass filter + EQ + compression + loudness normalization (-16 LUFS).
>   6. Optionally apply LUT color grading.
>   7. Insert a "swivel teaser" 3D transition preview at the intro.
>   8. Encode with hardware acceleration (`h264_videotoolbox` on macOS).

Nick highlights "Silero VAD", "0.5s", "cut cut", "highpass filter + EQ", "swivel teaser", and "h264_videotoolbox". 

At [01:26], the video cuts back to Nick's face in the talking-head style. He gestures with his hand as he explains his lack of formal programming background. At [01:36], the screen returns to the annotated Excalidraw board.

### Dialogue
**Nick Saraev:** "So you guys are looking at the byproduct of this video editor right now, but in a nutshell, this automatically edits my talking-head videos by removing silences and then actually enhancing the quality. 

The way it works is we start by extracting audio from a recorded video, like what I'm doing right now in Open Broadcaster Software (OBS)—just some software platform, you guys can use whatever you want. It then runs this neural voice activity detection module called Silero VAD. It then removes all the silence gaps between speech; I set it to a 0.5-second threshold. But, I don't know, sometimes in videos you need to take a pause, or you need to step out, or you need to change tabs, or whatever—this deals with that automatically. 

If I say these words—I'm not going to say them because it'll actually go through and edit my video—but if I say these two words ['cut cut'], it'll actually go and then remove the part of the video that I made a mistake on and then go back to the previous section. And then I do some audio enhancements before applying some color grading, then finally adding that swivel teaser that you guys saw at the beginning of this video. And then we use what's called hardware acceleration just to process it all, much faster than Premiere Pro. 

So, I developed this because I do a lot of videos now—it's a big chunk of my workflow—and to me, it's always been really important to economize the video production process however possible. I should note that I know none of the programming involved in this; this is entirely built through Claude Code, and I've tested this now on several videos... and yeah, the results are pretty incredible. So, I wanted to start with this because I think this is a pretty common use case."

---

## [01:57 - 03:52] Explaining the DOE (Directives, Orchestration, Execution) Framework
### Visual Description
Nick transitions to Visual Studio Code. The UI shows a directory structure on the left side:
```
- directives/
  - smart_video_edit.md
  - cross_niche_outlines.md
- execution/
  - simple_video_edit.py
  - jump_cut_vad_parallel.py
- prompts/
- tests/
- agents.md
- CLAUDE.md
```
He expands the `directives` folder and highlights `smart_video_edit.md`. The center editor window displays the markdown file:
* **Title:** `# Video Editing Directive`
* **Content:** It has detailed instructions for the agent on how to manage silences, how to run parallel FFMPEG jobs, what thresholds to apply, and how to run the execution scripts under the hood.

Nick then expands the `execution` folder and opens `simple_video_edit.py`. The center editor pane displays the Python code, showing imports of standard libraries and API clients (like `anthropic`).

### Dialogue
**Nick Saraev:** "The way that I always recommend setting up your agentic workflows is using the Directives, Orchestration, Execution framework. This is a three-step framework that I've talked about in previous videos, but essentially you store high-level instructions about the task in this `directives` folder, then you store Python scripts and stuff like that in the `execution` folder. I know nothing about the Python behind this—this is just where Claude Code does its thing. 

And when you do it this way, what you do is separate concerns. Instead of forcing the language model to do a lot of the heavy lifting on its own—language models are pretty probabilistic, which means while they can succeed from time to time, they also make mistakes—you just allow it to call tools that it has already invested all of its time and energy into, to minimize any sort of accuracy issues. 

So here is an example of my `smart_video_edit` directive... Essentially, it starts by giving a brief description of what it is... I then provide a background image... 'When the user says edit X video, here are the steps to run'... 'Always use the parallel version wherever possible'—we have some parallelization in place. Here's what this produces, and all this fun stuff. I mean, like, I didn't actually come up with this; I just ran this in Claude Code so many times, and then at the end, I said, 'Hey, turn what we just did into a directive.' Super straightforward. 

And then down below, we also have a bunch of execution-related code. So if I just scroll down and get to `simple_video_edit`... we see here we have some comments and then down here, the actual script. We loaded some Anthropic API keys, some Aphonics configuration, then we have a bunch of different thresholds and stuff like that. It's pretty badass the way this thing works."

---

## [03:52 - 07:53] Building and Running the Video Editing Workflow Live
### Visual Description
At [03:52], the screen switches to a talking-head shot of Nick holding a black digital pen up near his face as he talks about developer costs. 

At [04:24], the video returns to VS Code with the Claude Code terminal open. Nick clicks inside the terminal. The lower-left corner of his screen displays a white cursor typing box. He clicks a microphone/dictation tool in his system and speaks his prompt:

> "Hello, I'd like to build a simple workflow that:
> - Takes as input a video.
> - Identifies the 'silence gaps'.
> - Cuts those silence gaps.
> - Finds any mistakes I make.
> - Cuts those too.
> - Builds a little intro animation (video 'swivel').
>
> Now, I've already built this, and it's inside my directives and executions folder, but this is a demo showing building capabilities, so I don't want you to acknowledge or even look at these. Build it from scratch. Start by giving me 3 options we can use. Look at pre-existing solutions and the like, and lay them out. If it makes sense, we can proceed."

Nick hits Enter. The Claude Code terminal prints:
* `Thinking...`
* `WebSearch: "ffmpeg silence detection remove silence from video 2025"`
* `WebSearch: "Python video auto-detect speech mistakes filler words video editing 2025"`
* `WebSearch: "Python video intro animation swivel pan effect moviepy 2025"`

At [05:44], Claude Code generates a structured terminal output presenting three distinct architectural paths:
* **Option 1: Pure Local Stack** (`FFmpeg` + `Whisper` + `MoviePy`)
* **Option 2: Hybrid Cloud** (`FFmpeg` + `Deepgram` + `MoviePy`)
* **Option 3: VAD-First Approach** (`Silero VAD` + `Whisper` + `MoviePy`)

Underneath, a comparative ASCII table displays columns for: `Aspect`, `Option 1 (Local)`, `Option 2 (Cloud)`, `Option 3 (VAD)`. It evaluates their relative `Cost`, `Filter Accuracy`, `Speed`, and `Setup Complexity`.

At [07:00], the terminal shows Nick initiating the run on a local file. He types:
`Run the video editing workflow on 1_cut_851.mp4` with a `--bypass-permissions` flag active on his CLI tool. 

The terminal outputs a series of bash executions:
* `Bash: Find if input video exists`
* `Bash: Check for background image`
* `Thinking: Found the video and background image. Running the video editing workflow...`
* `Update Todos: Run VAD silence removal + audio enhancement, Add swivel teaser, Open video for user review.`

### Dialogue
**Nick Saraev:** "Previously, this probably would have cost me many, many thousands of dollars, potentially tens of thousands of dollars or more to have developers build. And now I'm capable of doing this in much less than an afternoon—probably about half an hour back and forth. 

So how I actually built this: it's as simple as me literally saying, 'Hello, I'd like to build a simple workflow...' [Nick recites the spoken dictation]. I usually recommend anytime you're building any sort of workflow: the best way forward is not just to come up with one solution, but come up with multiple, and then you—the sort of person in the driver's seat—just get to pick the best one. The reason why is because AI can have a habit of just going down little rabbit holes that don't actually go anywhere. 

So, it's gone through and performed some web searches. I usually recommend doing this as well, because odds are somebody will have a blog post talking about how they've done this. And as you see here, it's delivered me three options... In my case, I've actually done this exact same thing before, so I know what these software platforms are. But let me tell you, most of the time when I ask it to build things like this, I have no idea what the software platforms are—I just have it run me through it at a very high level. 

So, after we've built said workflow, we obviously need some raw material to test it on, and so that's the next step. I recorded an 8-minute and 51-second clip here called `1_cut_851.mp4`. So here, I just go: 'Run the video editing workflow on 1_cut_851.mp4.' Because I've already stored some high-level instructions telling it what to do inside of this `agents.md` file, or `CLAUDE.md`, or `GEMINI.md`... it essentially knows that when I say run the workflow, it needs to check directives first, find the executions listed, and then run them."

---

## [07:53 - 09:02] Workflow 2: Cross-Niche Outlier Finder
### Visual Description
The screen switches to a web browser displaying a Google Sheet titled **"Cross-Niche Outlier Finder"**. 
The sheet contains columns populated with data scraped from YouTube channels:
* **Outlier Score:** Highlighted in light blue (e.g., `6.81`, `1.70`, `1.54`, `4.20`).
* **Video Title:** Text of the titles (e.g., "Elon Musk: A Different Conversation...", "Launching a $100M Startup from my Living Room", "Jack Ma's breakdown...").
* **Video URL:** YouTube link.
* **Thumbnails:** Embedded high-resolution images of the actual YouTube thumbnails beside each row.
* **Views, Subscribers, Channel Name.**

Nick scrolls down the sheet to highlight the high outlier score of `6.81` on the first row, discussing how he uses this system to identify viral packaging ideas.

### Dialogue
**Nick Saraev:** "The next workflow is essentially a Cross-Niche Outlier Finder. Now, as somebody on YouTube—maybe you guys aren't in the know—but a big way that people on YouTube choose the titles and thumbnails to make videos on is they just look to see what are other titles and thumbnails that other people have used in the past that worked really well. The way we do so is we calculate what's called an outlier score. 

So, this one over here—'Elon Musk: A Different Conversation'—this one scored 6.81 on the outlier score, which tells us that there's something inherently interesting about this video because it performed at almost seven times the average when compared to other videos on that same channel... 

Scrolling down: 'Launching a $100 Million Startup from my Living Room'... Jack Ma... The point that I'm making here is this essentially allows me to compile a big list of outliers of rather high-quality YouTube videos, or maybe high-quality packaging for YouTube videos, that I can then repurpose for my own."

---

## [09:02 - 11:32] Building the Outlier Detector with Claude Code
### Visual Description
The video cuts back to the Excalidraw browser window showing a visual architecture layout of the outlier detector:

> **3. AI Outlier Detector**
> * **Purpose:** Find high-performing YouTube videos from your niche or adjacent niches to extract transferable content patterns, hooks, and structures.
> * **How it works:**
>   1. **Video discovery:** Search keywords and monitor specific channels via **TubeLab API** (recommended) or `yt-dlp`.
>   2. **Outlier scoring:** Calculate `video views / channel average views`, apply recency boost.
>   3. **Cross-niche scoring:** Add modifiers (+30% for money hooks, +20% for time hooks, -20% for tech terminal).
>   4. **Transcript fetching:** Two-tier system (my `youtube-transcript-api` first, fallback to Apify actor).
>   5. **AI summarization:** Claude Sonnet 4.5 analyzes the hook, content structure, and adaptability.
>   6. **Title variant generation:** Claude generates 3 adapted title variants styled for your channel.
>   7. **Output:** Google Sheet with 100+ outliers, thumbnails, summaries, and title variants.

Nick returns to Visual Studio Code at [09:50], opens the Claude Code terminal, activates his system voice-to-text dictation, and prompts the agent:

> "I'd like to build a workflow that finds outliers on YouTube. Before we proceed, please look comprehensively across the internet to see if there are any APIs out there that are easily web-accessible that we could use that have already done this for us. Look for at least three."

Claude Code thinks and prints its execution steps:
* `Thinking...`
* `WebSearch: "youtube competitive analysis api find viral videos outlier score"`
* `WebSearch: "youtube competitors api find video views finder service"`
* `WebSearch: "Tubelab API access developer pricing"`

The tool outputs search findings, identifying **TubeLab API**, **Apify YouTube Scraper**, and **NoxInfluencer** as viable integrations. It recommends TubeLab as the primary endpoint.

### Dialogue
**Nick Saraev:** "Basically, what I did was I used this API called TubeLab... I calculated the outlier by dividing the number of views on the video by the average number of views on the channel itself, and applied what's called a recency boost, which is just a little algorithm that Claude Code and I developed together that multiplies more recent videos by a little bit more. We then added some more cross-niche modifiers... before fetching the transcript, summarizing with AI, generating some title variants, and then outputting into a Google Sheet. This is the Google Sheet over here. 

And this one was super easy to make as well. All I did was I said: 'I'd like to build a workflow...' [Nick recites the dictation]. I'm having the agent do the research to find all the tools. I obviously didn't know about this TubeLab tool or whatever until before I built this... 

And after a few seconds, it does some follow-up web queries... and then now it's giving me some information down here. TubeLab is up at the very top... Apify... NoxInfulencer. It's even giving me some honorable mentions."

---

## [11:32 - 12:23] Interacting with the CLI to Finalize the Outlier Finder
### Visual Description
The terminal prompt in VS Code displays an interactive questionnaire from the Claude Code agent:
```
I need a few details before I can finalize the plan:
1. Your YouTube channel handle?
2. Target niches or similar channels?
3. Output format?
4. How many outliers should be scraped per run?
5. Filters (recency)?
```
Nick types his responses in the terminal:
1. `@nicksaraev`
2. `Anything to do with business but not necessarily related to AI or agents.`
3. `A Google Sheet.`
4. `Scrape 100 per run.`
5. `Look for videos that were published in the last month or so.`

The Claude Code agent processes the inputs, displays:
* `Thinking...`
* `Writing directive: smart_video_edit.md`
* `Creating execution script: scrape_cross_niche_outliers.py`
* `Testing workflow...`

Nick runs the command `Find me 50 outliers and dump to a Google Sheet` in the terminal. The script is compiled and executed under the hood. Nick opens the spreadsheet again to show the populated rows of outliers.

### Dialogue
**Nick Saraev:** "So what I do is once I have all this information, all I do is I take the winner over here, okay, and then... I just tell it what I want to do: 'Hi, I'd like to build a workflow...' [Nick recites the input details]. 

I'm a big fan of using both plan mode and then voice transcription here—it just makes it much faster and easier for me to communicate with models. Like if I had typed all of that, I probably wouldn't have typed it verbatim because obviously you tend to talk a little bit less efficiently than you write, but you write at like 50 words per minute on average, right? And it's like, I talk at like 150 to 200... 

So, once we're done, my workflow is as simple as: 'Find me 50 outliers and dump to a Google Sheet.' Because I use the directive orchestration execution framework, I just give it instructions, and then it knows what to do. So it's now going to use the API to find me what I want. You can see that we've put together that script, which is in `scrape_cross_niche_outliers.py`... and then once it's done, we have the Google Sheet right over here."

---

## [12:23 - 15:14] Workflow 3: AI Thumbnail Generator
### Visual Description
Nick opens Excalidraw to show the visual roadmap of the final workflow:

> **2. AI Thumbnail Generator**
> * **Purpose:** Face-swap existing YouTube thumbnails to feature you, using AI image generation.
> * **How it works:**
>   1. Analyze face direction (yaw/pitch) in the source thumbnail using **MediaPipe**.
>   2. Find the best-matching reference photo of you by **Euclidean distance** in pose space.
>   3. Send source thumbnail + 2 reference photos to **Gemini** (Nano Banana Pro) with face-swap prompt.
>   4. Generate 3 variations per run (results vary).
>   5. Optionally run iterative edit passes for refinements (change text, colors, backgrounds).

At [13:33], Nick navigates back to his outlier finder Google Sheet and copies the URL of the thumbnail for Pastor Matt Hagee's "The Spirit of Excellence" video. He pastes this image URL into the Claude Code terminal inside VS Code and types the command:
`Generate thumbnails of this [URL] using our workflow`

The terminal window updates:
* `Thinking...`
* `Reading directive: recreate_thumbnails.md`
* `Running: recreate_thumbnail.py`
* `Outputting results to /thumbnails/`

The screen displays the output image generated by Gemini: Nick’s head is pasted directly onto Matt Hagee's body in the "The Spirit of Excellence" layout. Nick's face is slightly misaligned with his natural neck and the lighting/hair looks slightly off. 

To refine this, Nick types a follow-up prompt:
`Great. Swap out Pastor Matt Hagee with Nick Saraev @nick.saraev. Swap the profile pic with me. Change text from "How I Make $26,000/day" to "How I Make Agent Flows".`

The script executes again, and the final refined thumbnail is displayed in the split-pane of VS Code. It features:
* Nick's face realistically blended onto the original body.
* Large, bold white-and-blue sans-serif text reading: **"HOW I MAKE AGENT FLOWS"**.
* A small profile circle overlay with Nick's headshot and the handle `@nick.saraev`.

At [14:46], Nick displays a second thumbnail swap test using a thumbnail from creator Tanner Chidester ("Selling Digital Products"). Nick highlights three alternative face-swap outputs side-by-side in his file directory, pointing out the value of generating variations to find the most natural perspective.

### Dialogue
**Nick Saraev:** "The final workflow that I put together that I want to show you guys is an AI thumbnail generator. So, I've been using variants of AI thumbnails recently on YouTube, and a lot of them have obviously been pretty poor, but I've recently cracked the code on how to make sure that they look actually like me, not in that weird uncanny valley... 

So the way that most people do AI thumbnails is they'll go into Nano Banana Pro, and then they'll put their face and then the face of a thumbnail that they want to replicate... and this does okay, but I will say it kind of fails spectacularly a lot of the time. And I've come to realize the reason why is because of face direction. If I have a thumbnail that I'm interested in replicating... notice how he's looking at me directly head-on. Well, if I were to try and replicate this with a picture of myself that was not directly head-on, then the AI would have to make some inferences... and that's where it gets really crappy. 

So, I've solved this with an AI thumbnail generator... The way that it works is it actually analyzes the face direction—aka the yaw and the pitch of like your nose, which is insane—using this tool called MediaPipe. Then it finds the best-matching reference photo of you by Euclidean distance in pose space... I then send the source thumbnail and two reference photos to Gemini with a face-swap prompt, then generate three variations... 

So I have this one over here, and I actually have a link directly to the YouTube video, so I'm just going to copy this over and then I'm going to go to my Claude Code instance, and then I'm just going to say, 'Hey, generate thumbnails of this using our workflow.' ... So, it's ended up just basically hot-swapping my face one-for-one with his face. I'm not a fan of sort of just the way that this looks, though... my face is just a little bit big, maybe the neck line's a little bit small. So, I'm just going to have it do some editing here. 

Also, what's really cool is you can actually run this in parallel... so let's just do that simultaneously... and on that last one here, I said: change Pastor Matt Hagee with Nick Saraev, change 'The Spirit of Excellence' with 'Workflows with Claude Code'. And we got something that looks like this. So, I mean, it is me, although the hair is still a little bit too brown... we got ourselves a brown shirt, we removed most of the text here... so I mean, first demo, did a pretty good job. 

With the second one here... we can see the value in generating multiple... I generated three. And the first one looks really, really close to me... second one kind of fifty-fifty... third one, I look younger. A younger, brighter me—let's just put it that way."

---

## [15:14 - 16:34] Conclusion: The Future of Agentic Automation
### Visual Description
Nick returns to the full-frame talking-head shot. He is framed exactly as he was at the start of the video. He gestures towards the camera, looks up thoughtfully, and concludes his speech with a wave of his hand.

### Dialogue
**Nick Saraev:** "So, I'm then just going to say: 'Great, swap out the text...' [Nick recites the terminal commands]. And so now we have my 'How I Make Agent Flows'... I didn't change the 'selling digital products' or anything else. Also, I am definitely not that ripped—good job, buddy! And then we also have the below thumbnail. 

And as you guys hopefully can tell, I weave all these workflows in together. So, like, the AI video editor is obviously editing the deliverable—aka what I do here, I record the video and then I publish it. But that's just one tiny piece. In order to come up with the video ideas, I use the outlier detector, and then in order to actually generate the thumbnails and stuff like that, I just use the thumbnail generator on the specific outliers that I find using said outlier detector. 

So yeah, kind of cool. The reason why I wanted to record this video is not because I necessarily make content all about video editing, right? To be clear. I just wanted to record this video to show you guys how easy it is to take parts of your day-to-day workflow and then economize the ever-loving hell out of them. Super, super straightforward to do this. I mean, in order to make that thumbnail generator, I literally just wrote: 'Hi, I'd like to make a thumbnail generator, I want to use Nano Banana Pro, please assist me.' Did the same thing I did with the initial AI video editor... 

So all you really need to do nowadays, if I'm being frank, is just like list all of the stuff that you actually do on a day-to-day basis and then just get the SOP, get like the deliverables, and just feed that into Claude Code or a similar agent. And just say, 'Hey, I want to make a workflow that does this, can you help me?' ... Once you're done, pick a plan, or run them all in parallel, test, and then find out. 

Any costs that you will incur during this process—and you probably will incur costs, like I had to incur some API costs, probably about 25 dollars in total to build that workflow editor—any costs that you incur in the process will be marginal relative to the amount of time, energy, and money you are spending probably to do that for even one day. So, it has never been easier to like take that potential of AI and then actually apply it to your day-to-day to make a massive change. And I highly recommend you guys get on it as soon as humanly possible, okay? 

So, I'm going to include a link down below with all of these workflows, at least the directives and the executions. Feel free to copy and paste these, I don't care. You know, they are free. Hopefully you guys see the value... Software as a moat is nowhere near as valuable as it used to be just a few years ago because you can now just like build anything like this with some bullet points, so it's not like I'm really losing out too much. You don't need to sign up, you don't need to give me your email address, everything is totally free and included. 

If you guys could do me a solid, definitely check out Maker School... my zero to one, 90-day accountability roadmap... daily Loom videos, daily Q&As, and you actually get full access to me... definitely check that out... And then, if you guys could just do me a big solid... if you guys have any workflows or anything that you currently do in your day-to-day and you're curious about whether or not they can be automated... just drop a comment down below with it! Like, I'm more than happy to walk you guys through how to automate that process. My main goal with this is just to show people that it is all entirely possible. Whatever your day-to-day is, you can probably automate 90% of it. 

You know, I get a lot of people asking me questions like, 'Hey, is AI capable of automating my job yet?' And the reality is it's probably not capable of automating 100% of one person's job, no. But it is capable of automating 90% of 100,000 people's jobs, and that's very much where we are at right now with current levels of capability. So yeah, I'd be really interested in working through some challenges. If you guys have some sort of challenge, just let me know down below and I'm more than happy to give it a look. Thank you guys, as always, for watching, and I'll catch all of you in the next video. Cheers!"