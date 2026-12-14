# Skill Factory

**English** · [Русский](README.ru.md)

A collection of standalone skills for Claude Code and Codex. Install just the folder you need.

## Video

<a href="examples/motion-storyteller/README.md"><img align="right" width="124" src="examples/motion-storyteller/perspective/preview.gif" alt="Two stick figures holding a beam, seen from different angles"></a>

### [Motion Storyteller](video/motion-storyteller/SKILL.md)

Short **2D stick-figure films with animated infographics**. A faceless character hesitates, the camera moves, and the same action takes on a different meaning. The default look pairs high-contrast silhouettes and pools of light with sparse captions and counters that respond to events. For a process or comparison, a moving diagram can carry the story on its own.

Ask for a timed script, a storyboard, or an MP4 with editable source files. Specify another visual style or output language in the brief.

[Watch three examples](examples/motion-storyteller/) · [Story guide](video/motion-storyteller/references/story.md) · [Rendering](video/motion-storyteller/references/render.md)

<br clear="right">

## Learning

These Claude Code skills turn a source into a bilingual, interactive HTML study guide. The text is in Russian with English terminology and a language toggle. Each guide runs locally from a single HTML page and its image directory.

| Skill | Input | Output |
| --- | --- | --- |
| [Book Deepdive](learning/book-deepdive/) | Title and author | `books/<slug>/` with concept diagrams, illustrations, a glossary, quizzes and Q&A |
| [Podcast Deepdive](learning/podcast-deepdive/) | YouTube link | `podcasts/<slug>/` with chapter links, verified quotes, disagreements, a glossary and Q&A |

Parallel agents analyze the source and cross-check the findings. Edit the validated `book.json` or `podcast.json` and rebuild the page with the Python renderer.

[Explore the AI-First Company guide](https://mldogs.github.io/skill-factory/examples/podcast-deepdive/ai-first-company/ai-first-company.html) · [View its sources](examples/podcast-deepdive/ai-first-company/)

## Install

Clone the repository next to your project. Replace `your-project` with its folder name.

```sh
git clone https://github.com/mldogs/skill-factory
```

### Motion Storyteller

For Codex, copy the skill into the project.

```sh
mkdir -p your-project/.agents/skills
cp -R skill-factory/video/motion-storyteller your-project/.agents/skills/
```

For Claude Code, replace `.agents` with `.claude` in both commands. Invoke `$motion-storyteller` in Codex or `/motion-storyteller` in Claude Code.

> Show how the longer checkout line can move faster. Let the viewer pick a line. Use expressive stick figures, no narration, and show me the script first.

MP4 rendering uses `uv`, `ffmpeg` with libx264 and AAC, and `ffprobe`. Writing a script needs none of these. Rendering runs locally without an API key.

### Book Deepdive and Podcast Deepdive

```sh
mkdir -p your-project/.claude/skills
cp -R skill-factory/learning/book-deepdive your-project/.claude/skills/
cp -R skill-factory/learning/podcast-deepdive your-project/.claude/skills/
```

For all projects, copy to `~/.claude/skills/`. Restart Claude Code and use `/book-deepdive` or `/podcast-deepdive`.

##<br clear="right">

## Learning dependencies

- Claude Code with the Workflow tool for multi-agent analysis.
- `uv` to run `validate_book.py` and `validate_podcast.py` with their declared `jsonschema` dependency.
- `yt-dlp` for podcast subtitles only.
- An optional `.env` in the project root for generated illustrations.

```dotenv
OPEN_ROUTER_API_KEY=sk-or-...
IMG_MODEL=google/gemini-3.1-flash-image-preview   # optional
IMG_STYLE=...                                     # optional, custom art direction
```

Generated images are cached between builds. Without a key, each guide still includes locally rendered SVG diagrams.

## License

[MIT](LICENSE)
