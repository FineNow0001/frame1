{
  "product": {
    "name": "FRAME — AI‑Native Video Editor",
    "design_personality": {
      "keywords": [
        "editor‑grade",
        "keyboard‑first",
        "dense but calm",
        "cinematic contrast",
        "AI‑native (agent status everywhere)",
        "trustworthy + precise"
      ],
      "north_star": "Feels like a pro NLE fused with an IDE: fast navigation, crisp hierarchy, and confident AI actions without gimmicks."
    },
    "layout_principle": {
      "primary": "IDE workspace (activity rail + contextual left panel + center canvas + bottom timeline + right chat)",
      "patterns": [
        "Resizable panels (shadcn Resizable)",
        "Command palette overlay (shadcn Command)",
        "Collapsible right chat (shadcn Sheet/Collapsible)",
        "Information density via chips + tables + compact lists"
      ]
    }
  },

  "typography": {
    "font_pairing": {
      "ui": {
        "family": "Space Grotesk",
        "fallback": "ui-sans-serif, system-ui",
        "usage": "All UI labels, headings, buttons"
      },
      "mono": {
        "family": "JetBrains Mono",
        "fallback": "ui-monospace, SFMono-Regular",
        "usage": "Timecodes, shortcuts, transcript timestamps, debug/status readouts"
      }
    },
    "scale_tailwind": {
      "h1": "text-4xl sm:text-5xl lg:text-6xl font-semibold tracking-tight",
      "h2": "text-base md:text-lg font-medium text-muted-foreground",
      "body": "text-sm md:text-base leading-6",
      "small": "text-xs text-muted-foreground",
      "mono_small": "font-mono text-xs tracking-tight"
    },
    "editor_density_rules": [
      "Default UI text: 13–14px equivalent (Tailwind text-sm).",
      "Timeline labels + chips: 12px (text-xs).",
      "Avoid oversized headings inside the editor workspace; reserve large type for Projects page hero/empty states."
    ]
  },

  "color_system": {
    "notes": [
      "Dark editor-grade UI; avoid pure black (#000) for large surfaces.",
      "Accent is teal/cyan (no purple).",
      "Timeline semantic colors must be distinct and readable on dark backgrounds."
    ],
    "tokens_css": {
      "where": "/app/frontend/src/index.css (replace :root and .dark tokens)",
      "css": ":root {\n  --background: 220 20% 98%;\n  --foreground: 222 47% 11%;\n  --card: 0 0% 100%;\n  --card-foreground: 222 47% 11%;\n  --popover: 0 0% 100%;\n  --popover-foreground: 222 47% 11%;\n  --primary: 188 86% 35%;\n  --primary-foreground: 210 40% 98%;\n  --secondary: 220 14% 96%;\n  --secondary-foreground: 222 47% 11%;\n  --muted: 220 14% 96%;\n  --muted-foreground: 215 16% 40%;\n  --accent: 188 86% 35%;\n  --accent-foreground: 210 40% 98%;\n  --destructive: 0 72% 51%;\n  --destructive-foreground: 210 40% 98%;\n  --border: 220 13% 91%;\n  --input: 220 13% 91%;\n  --ring: 188 86% 35%;\n  --radius: 0.75rem;\n\n  /* FRAME custom */\n  --surface-0: 220 20% 98%;\n  --surface-1: 0 0% 100%;\n  --surface-2: 220 14% 96%;\n  --shadow-color: 220 40% 2%;\n\n  --keep: 152 62% 42%;\n  --uncertain: 43 96% 56%;\n  --remove: 0 72% 51%;\n  --playhead: 188 92% 45%;\n}\n\n.dark {\n  --background: 222 22% 8%;\n  --foreground: 210 40% 96%;\n  --card: 222 22% 10%;\n  --card-foreground: 210 40% 96%;\n  --popover: 222 22% 10%;\n  --popover-foreground: 210 40% 96%;\n\n  /* Teal-cyan accent */\n  --primary: 188 92% 45%;\n  --primary-foreground: 222 22% 10%;\n\n  --secondary: 222 18% 14%;\n  --secondary-foreground: 210 40% 96%;\n\n  --muted: 222 18% 14%;\n  --muted-foreground: 215 18% 70%;\n\n  --accent: 188 92% 45%;\n  --accent-foreground: 222 22% 10%;\n\n  --destructive: 0 72% 51%;\n  --destructive-foreground: 210 40% 96%;\n\n  --border: 222 16% 18%;\n  --input: 222 16% 18%;\n  --ring: 188 92% 45%;\n\n  /* FRAME custom surfaces */\n  --surface-0: 222 22% 8%;\n  --surface-1: 222 22% 10%;\n  --surface-2: 222 18% 14%;\n  --surface-3: 222 16% 18%;\n\n  /* Timeline semantics */\n  --keep: 152 62% 42%;\n  --uncertain: 43 96% 56%;\n  --remove: 0 72% 51%;\n  --playhead: 188 92% 45%;\n\n  /* Caption overlay */\n  --caption-bg: 222 22% 10%;\n  --caption-fg: 210 40% 98%;\n}\n"
    },
    "semantic_usage": {
      "backgrounds": {
        "app": "bg-background (dark: near-charcoal)",
        "panels": "bg-[hsl(var(--surface-1))]",
        "panel_alt": "bg-[hsl(var(--surface-2))]",
        "borders": "border-border/60 (use opacity for subtle separators)"
      },
      "text": {
        "primary": "text-foreground",
        "secondary": "text-muted-foreground",
        "mono": "font-mono text-muted-foreground"
      },
      "status": {
        "agent_running": "teal accent + subtle pulse",
        "success": "keep",
        "warning": "uncertain",
        "danger": "remove"
      }
    },
    "gradient_policy": {
      "allowed": [
        "Only as a subtle decorative overlay in hero/empty states (<=20% viewport)",
        "Never on timeline segments, chips, or reading-heavy panels"
      ],
      "safe_gradient_examples": [
        "bg-[radial-gradient(60%_60%_at_20%_0%,hsla(188,92%,45%,0.18)_0%,transparent_60%)]",
        "bg-[linear-gradient(135deg,hsla(188,92%,45%,0.14)_0%,transparent_55%)]"
      ]
    }
  },

  "spacing_grid": {
    "desktop_canvas": {
      "target": "1440px+",
      "grid": "12-col mental model; actual layout uses flex + Resizable panels",
      "gaps": "gap-3 (12px) default; gap-4 (16px) between major regions",
      "panel_padding": "p-3 (12px) compact; p-4 (16px) for dialogs"
    },
    "timeline_metrics": {
      "timeline_height": "h-[220px] (desktop)",
      "track_height": "h-10 (video), h-12 (audio waveform), h-9 (captions)",
      "track_gap": "gap-2",
      "ruler_height": "h-7",
      "playhead_width": "w-[2px]",
      "segment_radius": "rounded-md",
      "segment_min_width": "min-w-[10px]"
    }
  },

  "components": {
    "component_path": {
      "shadcn_primary": [
        "/app/frontend/src/components/ui/button.jsx",
        "/app/frontend/src/components/ui/badge.jsx",
        "/app/frontend/src/components/ui/card.jsx",
        "/app/frontend/src/components/ui/command.jsx",
        "/app/frontend/src/components/ui/dialog.jsx",
        "/app/frontend/src/components/ui/dropdown-menu.jsx",
        "/app/frontend/src/components/ui/input.jsx",
        "/app/frontend/src/components/ui/menubar.jsx",
        "/app/frontend/src/components/ui/progress.jsx",
        "/app/frontend/src/components/ui/resizable.jsx",
        "/app/frontend/src/components/ui/scroll-area.jsx",
        "/app/frontend/src/components/ui/separator.jsx",
        "/app/frontend/src/components/ui/sheet.jsx",
        "/app/frontend/src/components/ui/skeleton.jsx",
        "/app/frontend/src/components/ui/sonner.jsx",
        "/app/frontend/src/components/ui/tabs.jsx",
        "/app/frontend/src/components/ui/tooltip.jsx"
      ],
      "custom_components_to_create": [
        "/app/frontend/src/components/ActivityBar.js",
        "/app/frontend/src/components/ExplorerPanel.js",
        "/app/frontend/src/components/TranscriptChips.js",
        "/app/frontend/src/components/VideoStage.js",
        "/app/frontend/src/components/Timeline.js",
        "/app/frontend/src/components/AgentPanels/SilenceReviewPanel.js",
        "/app/frontend/src/components/AgentPanels/RetakePanel.js",
        "/app/frontend/src/components/AgentPanels/CaptionsPanel.js",
        "/app/frontend/src/components/AgentPanels/BRollPanel.js",
        "/app/frontend/src/components/ChatPane.js",
        "/app/frontend/src/components/CommandPalette.js",
        "/app/frontend/src/components/ExportDialog.js",
        "/app/frontend/src/components/UploadDropzone.js"
      ]
    },

    "top_bar": {
      "layout": "h-12 flex items-center justify-between px-3 border-b border-border/60 bg-[hsl(var(--surface-1))]",
      "left": "Project name (truncate) + breadcrumb",
      "center": "Agent status pills (Transcribing / Silence Agent / Captions Agent) with progress",
      "right": "Export button + Cmd+K hint chip",
      "data_testids": {
        "project_name": "editor-topbar-project-name",
        "export_button": "editor-topbar-export-button",
        "command_hint": "editor-topbar-command-hint"
      }
    },

    "activity_bar": {
      "layout": "w-14 border-r border-border/60 bg-[hsl(var(--surface-2))] flex flex-col items-center py-2 gap-1",
      "item": {
        "base": "w-10 h-10 rounded-lg grid place-items-center text-muted-foreground hover:text-foreground hover:bg-white/5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--ring))]",
        "active": "bg-white/7 text-foreground shadow-[0_0_0_1px_hsla(188,92%,45%,0.35)]"
      },
      "icons": "Use lucide-react icons only",
      "data_testids": {
        "rail": "editor-activity-rail",
        "media": "activity-rail-media",
        "transcript": "activity-rail-transcript",
        "agents": "activity-rail-agents",
        "captions": "activity-rail-captions",
        "broll": "activity-rail-broll",
        "exports": "activity-rail-exports"
      }
    },

    "left_panel": {
      "container": "min-w-[320px] max-w-[420px] bg-[hsl(var(--surface-1))] border-r border-border/60",
      "header": "h-10 px-3 flex items-center justify-between border-b border-border/60",
      "tabs": "Use shadcn Tabs for Media / Transcript / Agents",
      "data_testids": {
        "panel": "editor-left-panel",
        "tabs": "editor-left-panel-tabs"
      }
    },

    "transcript_chips": {
      "chip": {
        "base": "inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs border border-border/60 bg-white/3 hover:bg-white/6",
        "active": "border-[hsla(188,92%,45%,0.55)] bg-[hsla(188,92%,45%,0.12)] text-foreground",
        "confidence_low": "border-[hsla(43,96%,56%,0.45)]",
        "confidence_bad": "border-[hsla(0,72%,51%,0.45)]"
      },
      "word_chip": {
        "base": "rounded-md px-1.5 py-0.5 text-xs leading-5 hover:bg-white/6",
        "selected": "bg-[hsla(188,92%,45%,0.14)] outline outline-1 outline-[hsla(188,92%,45%,0.35)]"
      },
      "interaction": [
        "Click word chip seeks video to that timestamp",
        "Shift+Click selects a range",
        "Hover shows tooltip with timecode + confidence"
      ],
      "data_testids": {
        "container": "transcript-chip-container",
        "word": "transcript-word-chip",
        "search": "transcript-search-input"
      }
    },

    "video_stage": {
      "container": "flex-1 bg-[hsl(var(--surface-0))]",
      "stage": "relative mx-auto my-3 w-[min(980px,100%)] aspect-video rounded-xl overflow-hidden bg-black shadow-[0_12px_40px_hsla(0,0%,0%,0.45)]",
      "overlay_top": "absolute top-3 left-3 flex gap-2",
      "badge": "Use shadcn Badge with custom variants (agent/status)",
      "caption_overlay": {
        "wrapper": "absolute inset-x-0 bottom-6 px-6",
        "bubble": "mx-auto max-w-[85%] rounded-lg bg-[hsla(var(--caption-bg),0.72)] backdrop-blur-md px-4 py-2 text-center text-[15px] font-medium text-[hsl(var(--caption-fg))] shadow-[0_10px_30px_hsla(0,0%,0%,0.35)]",
        "stroke": "Optional: text-shadow via CSS utility class for readability"
      },
      "data_testids": {
        "player": "editor-video-player",
        "caption": "editor-caption-overlay",
        "agent_badges": "editor-video-agent-badges"
      }
    },

    "timeline": {
      "container": "h-[220px] border-t border-border/60 bg-[hsl(var(--surface-1))]",
      "ruler": "h-7 px-3 flex items-center justify-between text-xs text-muted-foreground border-b border-border/60",
      "tracks": "p-3 space-y-2",
      "track_row": "relative rounded-lg bg-white/3 border border-border/60",
      "segment": {
        "base": "absolute top-1 bottom-1 rounded-md border border-black/20",
        "keep": "bg-[hsla(var(--keep),0.55)] hover:bg-[hsla(var(--keep),0.68)]",
        "uncertain": "bg-[hsla(var(--uncertain),0.55)] hover:bg-[hsla(var(--uncertain),0.68)]",
        "remove": "bg-[hsla(var(--remove),0.50)] hover:bg-[hsla(var(--remove),0.62)]",
        "selected": "outline outline-2 outline-[hsla(188,92%,45%,0.55)]"
      },
      "playhead": "absolute top-0 bottom-0 w-[2px] bg-[hsl(var(--playhead))] shadow-[0_0_0_1px_hsla(188,92%,45%,0.35)]",
      "audio_waveform": "Render as vertical bars inside the audio track row; bars use bg-white/35 with peaks in bg-white/55",
      "caption_track": "Caption chips are small rounded-md blocks with bg-white/6 border-border/60; active caption uses teal outline",
      "micro_interactions": [
        "Drag playhead: cursor-col-resize; playhead snaps to segment edges when holding Shift",
        "Hover segment shows tooltip with start/end time + confidence",
        "Selected segment shows teal outline + subtle glow"
      ],
      "data_testids": {
        "container": "timeline-container",
        "playhead": "timeline-playhead",
        "segment": "timeline-segment",
        "track_video": "timeline-track-video",
        "track_audio": "timeline-track-audio",
        "track_captions": "timeline-track-captions"
      }
    },

    "chat_pane": {
      "container": "w-[380px] border-l border-border/60 bg-[hsl(var(--surface-1))]",
      "header": "h-10 px-3 flex items-center justify-between border-b border-border/60",
      "messages": "Use ScrollArea; assistant messages slightly tinted bg-white/3; user messages align right with bg-[hsla(188,92%,45%,0.12)]",
      "composer": "Textarea + Send button; include shortcut hint (Enter to send, Shift+Enter newline)",
      "open_close": "Cmd+L toggles; animate width with Framer Motion",
      "data_testids": {
        "pane": "editor-chat-pane",
        "toggle": "editor-chat-toggle",
        "input": "editor-chat-input",
        "send": "editor-chat-send-button",
        "message": "editor-chat-message"
      }
    },

    "command_palette": {
      "component": "shadcn Command inside Dialog",
      "overlay": "bg-black/50 backdrop-blur-sm",
      "panel": "w-[min(720px,92vw)] rounded-2xl border border-border/60 bg-[hsl(var(--surface-1))] shadow-[0_30px_80px_hsla(0,0%,0%,0.55)]",
      "input": "CommandInput with placeholder 'Search actions or transcript…'",
      "groups": [
        "Actions (Export, Add captions, Remove silences)",
        "Transcript search results (jump to timestamp)",
        "Recent commands"
      ],
      "data_testids": {
        "dialog": "command-palette-dialog",
        "input": "command-palette-input",
        "item": "command-palette-item"
      }
    },

    "agent_panels": {
      "silence_review": {
        "layout": "Table list of intervals with confidence + preview button + approve toggle",
        "controls": "Apply Cuts (primary) + Undo (secondary)",
        "row_colors": "Use left border color: keep/uncertain/remove based on recommendation",
        "data_testids": {
          "panel": "silence-review-panel",
          "apply": "silence-review-apply-cuts-button",
          "undo": "silence-review-undo-button",
          "row": "silence-review-row",
          "toggle": "silence-review-approve-toggle"
        }
      },
      "retake": {
        "layout": "Accordion grouped by line; each take shows clarity/energy/pacing scores as mini bars",
        "pick": "Primary button 'Use this take'",
        "data_testids": {
          "panel": "retake-panel",
          "take": "retake-take-item",
          "use": "retake-use-take-button"
        }
      },
      "captions": {
        "layout": "Tabs for presets (YouTube/TikTok/Doc/Minimal) + live preview toggle",
        "controls": "Font size slider, safe-area padding slider, background opacity slider",
        "data_testids": {
          "panel": "captions-panel",
          "preset": "captions-preset-tab",
          "apply": "captions-apply-button"
        }
      },
      "broll": {
        "layout": "Card grid of clips with AI tags; 'Suggested placements' list mapped to transcript moments",
        "interaction": "Drag clip onto timeline; click suggestion jumps playhead",
        "data_testids": {
          "panel": "broll-panel",
          "clip": "broll-clip-card",
          "suggestion": "broll-suggestion-item",
          "place": "broll-place-button"
        }
      }
    },

    "projects_page": {
      "layout": "Max width 1200; left-aligned header; grid of cards",
      "card": "Use shadcn Card; thumbnail aspect-video; meta row with duration + updated",
      "empty_state": "Upload/Start project CTA with subtle teal radial overlay (<=20% viewport)",
      "data_testids": {
        "grid": "projects-grid",
        "create": "projects-create-button",
        "card": "project-card",
        "delete": "project-delete-button"
      }
    },

    "upload_dropzone": {
      "style": "Dashed border, large hit area, shows progress bar + file list",
      "classes": "rounded-2xl border border-dashed border-border/70 bg-white/2 hover:bg-white/4 p-8",
      "progress": "Use shadcn Progress",
      "data_testids": {
        "dropzone": "upload-dropzone",
        "file": "upload-file-row",
        "progress": "upload-progress"
      }
    },

    "export_dialog": {
      "component": "shadcn Dialog",
      "presets": "RadioGroup for YouTube 16:9 / Vertical 9:16 / Podcast MP3 / SRT/VTT",
      "options": "Switch for burn-in captions; filename input",
      "job_progress": "Progress + status text + cancel",
      "data_testids": {
        "open": "export-open-button",
        "dialog": "export-dialog",
        "preset": "export-preset-option",
        "burn_in": "export-burn-in-switch",
        "start": "export-start-button",
        "download": "export-download-button"
      }
    }
  },

  "motion_microinteractions": {
    "library": {
      "recommended": "framer-motion",
      "install": "npm i framer-motion",
      "usage": [
        "Panel open/close (chat pane, command palette)",
        "Timeline segment selection (subtle scale/opacity)",
        "Agent running indicator (pulse)"
      ]
    },
    "principles": [
      "Fast UI: 120–180ms for hover, 180–240ms for panel transitions.",
      "Use easing: cubic-bezier(0.2, 0.8, 0.2, 1).",
      "No universal transition: never transition: all.",
      "Prefer opacity + background-color + box-shadow transitions; avoid transform transitions on layout containers."
    ],
    "examples": {
      "button": "transition-colors duration-150",
      "panel": "motion.div animate width/opacity",
      "agent_badge": "animate-pulse (only while running)"
    }
  },

  "accessibility": {
    "rules": [
      "WCAG AA contrast for text; muted text still must be readable on surface-1.",
      "Focus states: always visible (ring + outline).",
      "Keyboard shortcuts must be discoverable via tooltips and command palette hints.",
      "Reduced motion: respect prefers-reduced-motion (disable pulses and large transitions)."
    ],
    "focus_classes": "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--ring))] focus-visible:ring-offset-0"
  },

  "image_urls": {
    "projects_page_hero_background_optional": [
      {
        "url": "https://images.unsplash.com/photo-1657972170499-3376d9eb8f65?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjA1OTN8MHwxfHNlYXJjaHwzfHx2aWRlbyUyMGVkaXRpbmclMjB3b3Jrc3RhdGlvbiUyMGRhcmt8ZW58MHx8fGJsdWV8MTc4MzE1MzAyNnww&ixlib=rb-4.1.0&q=85",
        "category": "projects",
        "description": "Subtle blurred workstation photo for Projects empty state background (use opacity 0.08–0.12 + blur)."
      },
      {
        "url": "https://images.unsplash.com/photo-1637249769470-3c4f4506a263?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjA1OTN8MHwxfHNlYXJjaHwxfHx2aWRlbyUyMGVkaXRpbmclMjB3b3Jrc3RhdGlvbiUyMGRhcmt8ZW58MHx8fGJsdWV8MTc4MzE1MzAyNnww&ixlib=rb-4.1.0&q=85",
        "category": "projects",
        "description": "Alternative hero/empty state image; crop to wide, keep very low opacity behind content."
      },
      {
        "url": "https://images.unsplash.com/photo-1660144425546-b07680e711d1?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjA1OTN8MHwxfHNlYXJjaHwyfHx2aWRlbyUyMGVkaXRpbmclMjB3b3Jrc3RhdGlvbiUyMGRhcmt8ZW58MHx8fGJsdWV8MTc4MzE1MzAyNnww&ixlib=rb-4.1.0&q=85",
        "category": "projects",
        "description": "Abstract screen close-up; good for subtle texture behind cards (opacity <= 0.08)."
      }
    ]
  },

  "instructions_to_main_agent": {
    "global_css": [
      "Remove centered App-header styles; do not center the whole app container.",
      "Set body font to Space Grotesk; set code/mono areas to JetBrains Mono.",
      "Enable dark mode by default for editor routes (add class 'dark' on html/body or app root).",
      "Implement custom utility classes for timeline + caption overlay; keep them in index.css under @layer utilities."
    ],
    "page_structure": {
      "projects": "Left-aligned header + create button; grid cards; empty state with UploadDropzone.",
      "editor": "TopBar + (ActivityBar | LeftPanel | CenterStage) + Timeline + Right ChatPane (collapsible).",
      "overlays": "CommandPalette (Cmd+K) and ExportDialog modal; both must trap focus."
    },
    "testing": [
      "Add data-testid to every interactive element: buttons, inputs, toggles, tabs, timeline segments, playhead, chat composer.",
      "Use kebab-case test ids describing role (not appearance)."
    ],
    "performance": [
      "Avoid heavy 3D; keep animations subtle.",
      "Timeline should virtualize long lists if needed; transcript chips should use ScrollArea."
    ]
  },

  "general_ui_ux_design_guidelines_appendix": "- You must **not** apply universal transition. Eg: `transition: all`. This results in breaking transforms. Always add transitions for specific interactive elements like button, input excluding transforms\n- You must **not** center align the app container, ie do not add `.App { text-align: center; }` in the css file. This disrupts the human natural reading flow of text\n- NEVER: use AI assistant Emoji characters like`🤖🧠💭💡🔮🎯📚🎭🎬🎪🎉🎊🎁🎀🎂🍰🎈🎨🎰💰💵💳🏦💎🪙💸🤑📊📈📉💹🔢🏆🥇 etc for icons. Always use **FontAwesome cdn** or **lucid-react** library already installed in the package.json\n\n **GRADIENT RESTRICTION RULE**\nNEVER use dark/saturated gradient combos (e.g., purple/pink) on any UI element.  Prohibited gradients: blue-500 to purple 600, purple 500 to pink-500, green-500 to blue-500, red to pink etc\nNEVER use dark gradients for logo, testimonial, footer etc\nNEVER let gradients cover more than 20% of the viewport.\nNEVER apply gradients to text-heavy content or reading areas.\nNEVER use gradients on small UI elements (<100px width).\nNEVER stack multiple gradient layers in the same viewport.\n\n**ENFORCEMENT RULE:**\n    • Id gradient area exceeds 20% of viewport OR affects readability, **THEN** use solid colors\n\n**How and where to use:**\n   • Section backgrounds (not content backgrounds)\n   • Hero section header content. Eg: dark to light to dark color\n   • Decorative overlays and accent elements only\n   • Hero section with 2-3 mild color\n   • Gradients creation can be done for any angle say horizontal, vertical or diagonal\n\n- For AI chat, voice application, **do not use purple color. Use color like light green, ocean blue, peach orange etc**\n\n</Font Guidelines>\n\n- Every interaction needs micro-animations - hover states, transitions, parallax effects, and entrance animations. Static = dead. \n   \n- Use 2-3x more spacing than feels comfortable. Cramped designs look cheap.\n\n- Subtle grain textures, noise overlays, custom cursors, selection states, and loading animations: separates good from extraordinary.\n   \n- Before generating UI, infer the visual style from the problem statement (palette, contrast, mood, motion) and immediately instantiate it by setting global design tokens (primary, secondary/accent, background, foreground, ring, state colors), rather than relying on any library defaults. Don't make the background dark as a default step, always understand problem first and define colors accordingly\n    Eg: - if it implies playful/energetic, choose a colorful scheme\n           - if it implies monochrome/minimal, choose a black–white/neutral scheme\n\n**Component Reuse:**\n\t- Prioritize using pre-existing components from src/components/ui when applicable\n\t- Create new components that match the style and conventions of existing components when needed\n\t- Examine existing components to understand the project's component patterns before creating new ones\n\n**IMPORTANT**: Do not use HTML based component like dropdown, calendar, toast etc. You **MUST** always use `/app/frontend/src/components/ui/ ` only as a primary components as these are modern and stylish component\n\n**Best Practices:**\n\t- Use Shadcn/UI as the primary component library for consistency and accessibility\n\t- Import path: ./components/[component-name]\n\n**Export Conventions:**\n\t- Components MUST use named exports (export const ComponentName = ...)\n\t- Pages MUST use default exports (export default function PageName() {...})\n\n**Toasts:**\n  - Use `sonner` for toasts\"\n  - Sonner component are located in `/app/src/components/ui/sonner.tsx`\n\nUse 2–4 color gradients, subtle textures/noise overlays, or CSS-based noise to avoid flat visuals."
}
