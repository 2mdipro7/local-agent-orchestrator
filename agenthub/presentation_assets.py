"""Explicit public asset allowlist shared by build, package and installer."""
ICON_NAMES = ('orchestrator', 'activity', 'models', 'skills', 'send', 'tasks', 'stop', 'artifact', 'review', 'connection')
ICON_FILES = tuple('agenthub/assets/icons/' + name + suffix + '.png'
                   for name in ICON_NAMES for suffix in ('', '-dark'))
PLUGIN_FILES = ('plugin/plugin.json', 'plugin/mcp.json', 'plugin/server/launcher.js',
                'plugin/assets/icon.png', 'plugin/assets/icon-dark.png',
                'plugin/skills/local-agent-workflow/SKILL.md')
PRESENTATION_FILES = ICON_FILES + PLUGIN_FILES + ('docs/ICONS-AND-STATUS.md',)
