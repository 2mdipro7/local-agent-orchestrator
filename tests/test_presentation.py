import base64
import io
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch
import zlib

from agenthub import __version__
from agenthub.mcp import serve, TOOLS
from agenthub.presentation import SUPPORTED_PROTOCOLS, icons, _icon_src
from agenthub.presentation_assets import PRESENTATION_FILES


class PresentationTests(unittest.TestCase):
    def exchange(self, version):
        source=io.StringIO('\n'.join(json.dumps(r) for r in [
            {'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':version,'clientInfo':{'name':'fixture'}}},
            {'jsonrpc':'2.0','method':'notifications/initialized'},
            {'jsonrpc':'2.0','id':2,'method':'tools/list'}])+'\n')
        sink=io.StringIO()
        serve(hub=object(),source=source,sink=sink)
        return [json.loads(line)['result'] for line in sink.getvalue().splitlines()]

    def test_negotiation_and_version_gated_metadata(self):
        for version in (*SUPPORTED_PROTOCOLS,'unknown'):
            with self.subTest(version=version):
                info,tools=self.exchange(version)
                selected=version if version in SUPPORTED_PROTOCOLS else SUPPORTED_PROTOCOLS[-1]
                self.assertEqual(info['protocolVersion'],selected)
                self.assertEqual(info['serverInfo']['name'],'local-agent-orchestrator')
                self.assertEqual(info['serverInfo']['version'],__version__)
                self.assertEqual(info['capabilities'],{'tools':{}})
                self.assertEqual({t['name'] for t in tools['tools']},{t[0] for t in TOOLS})
                for item in [info['serverInfo'],*tools['tools']]:
                    self.assertEqual('title' in item,selected >= '2025-06-18')
                    self.assertEqual('icons' in item,selected == '2025-11-25')
                    if 'icons' in item: self.assertEqual(len(item['icons']),2)

    def test_png_assets_are_valid_bounded_and_packaged(self):
        root=Path(__file__).resolve().parents[1]
        for name in PRESENTATION_FILES: self.assertTrue((root/name).is_file(),name)
        _,tools=self.exchange('2025-11-25')
        self.assertLess(len(json.dumps(tools)),150000)
        for tool in tools['tools']:
            for icon in tool['icons']:
                self.assertEqual(icon['mimeType'],'image/png')
                self.assertEqual(icon['sizes'],['96x96'])
                self.assertTrue(icon['src'].startswith('data:image/png;base64,'))
                raw=base64.b64decode(icon['src'].split(',',1)[1],validate=True)
                self.assertLess(len(raw),16384)
                self.assertEqual(raw[:8],b'\x89PNG\r\n\x1a\n')
                self.assertEqual(struct.unpack('!II',raw[16:24]),(96,96))
                offset=8; image=b''
                while offset < len(raw):
                    length=struct.unpack('!I',raw[offset:offset+4])[0]
                    kind=raw[offset+4:offset+8]; payload=raw[offset+8:offset+8+length]
                    checksum=struct.unpack('!I',raw[offset+8+length:offset+12+length])[0]
                    self.assertEqual(zlib.crc32(kind+payload)&0xffffffff,checksum)
                    if kind==b'IDAT': image+=payload
                    offset+=length+12
                self.assertEqual(len(zlib.decompress(image)),96*(1+96*4))

    def test_missing_cosmetic_assets_do_not_break_server(self):
        _icon_src.cache_clear()
        with patch('agenthub.presentation.Path.read_bytes',side_effect=FileNotFoundError):
            info,tools=self.exchange('2025-11-25')
            self.assertEqual(info['serverInfo']['icons'],[])
            self.assertEqual(len(tools['tools']),len(TOOLS))
        _icon_src.cache_clear()

    def test_plugin_assets_resolve_and_launch_installed_server(self):
        root=Path(__file__).resolve().parents[1]/'plugin'
        plugin=json.loads((root/'plugin.json').read_text())
        self.assertEqual(plugin['version'],__version__)
        interface=plugin['extensions']['com.openai']['interface']
        for key in ('logo','logoDark','composerIcon','composerIconDark'):
            self.assertTrue((root/interface[key]).is_file())
        launcher=(root/'server/launcher.js').read_text()
        self.assertIn('LocalAgentOrchestratorMCP.exe',launcher)
        self.assertNotIn('mmdip',launcher)
        self.assertNotIn('orchestrator.py',launcher)
        self.assertIn('shell: false',launcher)


if __name__=='__main__': unittest.main()
