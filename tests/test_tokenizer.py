# Copyright 2015 moco_beta
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import copy
import os
import pickle
import re
import sys
import tempfile
from collections import Counter
from io import open
import unittest
import psutil
from janome.lattice import NodeType
from janome.tokenizer import Tokenizer
from janome.system_dic import SystemDictionary, MMapSystemDictionary

# TODO: better way to find package...
parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, parent_dir)

IS_64BIT = sys.maxsize > 2**32


def canonicalize_dotfile(dot):
    canonical = Counter()
    node_pattern = re.compile(
        r'^  (\d+\.\d+) \[label="(.*)\\n(-?\d+)",shape=(\w+),style=filled,'
        r'fillcolor=\w+,fontname=".*"\];$'
    )
    edge_pattern = re.compile(r'^  (\d+\.\d+) -> (\d+\.\d+) \[label="(-?\d+)".*\];$')

    for line in dot.splitlines():
        node_match = node_pattern.match(line)
        if node_match:
            _, label, cost, shape = node_match.groups()
            canonical[("node", label, cost, shape)] += 1
            continue

        edge_match = edge_pattern.match(line)
        if edge_match:
            _, _, cost = edge_match.groups()
            canonical[("edge", cost)] += 1
            continue

        if line not in ("digraph G {", "  rankdir=LR;", "  ranksep=2.0;", "}"):
            raise AssertionError(f"Unexpected dotfile line: {line}")

    return canonical


class TestTokenizer(unittest.TestCase):
    def test_initialize(self):
        t = Tokenizer()
        if IS_64BIT:
            self.assertIsInstance(t.sys_dic, MMapSystemDictionary)
        else:
            self.assertIsInstance(t.sys_dic, SystemDictionary)

    def test_tokenize_nommap(self):
        text = "すもももももももものうち"
        tokens = list(Tokenizer(mmap=False).tokenize(text))
        self.assertEqual(7, len(tokens))
        self._check_token(tokens[0], "すもも", "名詞,一般,*,*,*,*,すもも,スモモ,スモモ", NodeType.SYS_DICT)
        self._check_token(tokens[1], "も", "助詞,係助詞,*,*,*,*,も,モ,モ", NodeType.SYS_DICT)
        self._check_token(tokens[2], "もも", "名詞,一般,*,*,*,*,もも,モモ,モモ", NodeType.SYS_DICT)
        self._check_token(tokens[3], "も", "助詞,係助詞,*,*,*,*,も,モ,モ", NodeType.SYS_DICT)
        self._check_token(tokens[4], "もも", "名詞,一般,*,*,*,*,もも,モモ,モモ", NodeType.SYS_DICT)
        self._check_token(tokens[5], "の", "助詞,連体化,*,*,*,*,の,ノ,ノ", NodeType.SYS_DICT)
        self._check_token(tokens[6], "うち", "名詞,非自立,副詞可能,*,*,*,うち,ウチ,ウチ", NodeType.SYS_DICT)

    def test_tokenize_mmap(self):
        if sys.maxsize <= 2**32:
            # 32bit architecture
            return
        text = "すもももももももものうち"
        tokens = list(Tokenizer(mmap=True).tokenize(text))
        self.assertEqual(7, len(tokens))
        self._check_token(tokens[0], "すもも", "名詞,一般,*,*,*,*,すもも,スモモ,スモモ", NodeType.SYS_DICT)
        self._check_token(tokens[1], "も", "助詞,係助詞,*,*,*,*,も,モ,モ", NodeType.SYS_DICT)
        self._check_token(tokens[2], "もも", "名詞,一般,*,*,*,*,もも,モモ,モモ", NodeType.SYS_DICT)
        self._check_token(tokens[3], "も", "助詞,係助詞,*,*,*,*,も,モ,モ", NodeType.SYS_DICT)
        self._check_token(tokens[4], "もも", "名詞,一般,*,*,*,*,もも,モモ,モモ", NodeType.SYS_DICT)
        self._check_token(tokens[5], "の", "助詞,連体化,*,*,*,*,の,ノ,ノ", NodeType.SYS_DICT)
        self._check_token(tokens[6], "うち", "名詞,非自立,副詞可能,*,*,*,うち,ウチ,ウチ", NodeType.SYS_DICT)

    def test_tokenize2(self):
        text = "𠮷野屋"
        tokens = list(Tokenizer().tokenize(text))
        self.assertEqual(3, len(tokens))
        self._check_token(tokens[0], "𠮷", "記号,一般,*,*,*,*,𠮷,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[1], "野", "名詞,一般,*,*,*,*,野,ノ,ノ", NodeType.SYS_DICT)
        self._check_token(tokens[2], "屋", "名詞,接尾,一般,*,*,*,屋,ヤ,ヤ", NodeType.SYS_DICT)

        text = "한국어"
        tokens = list(Tokenizer().tokenize(text))
        self.assertEqual(1, len(tokens))
        self._check_token(tokens[0], "한국어", "記号,一般,*,*,*,*,한국어,*,*", NodeType.UNKNOWN)

    def test_tokenize_patched_dic(self):
        text = "令和元年"
        tokens = list(Tokenizer().tokenize(text))
        self.assertEqual(2, len(tokens))
        self._check_token(tokens[0], "令和", "名詞,固有名詞,一般,*,*,*,令和,レイワ,レイワ", NodeType.SYS_DICT)
        self._check_token(tokens[1], "元年", "名詞,一般,*,*,*,*,元年,ガンネン,ガンネン", NodeType.SYS_DICT)

    def test_tokenize_unknown(self):
        text = "2009年10月16日"
        tokens = list(Tokenizer().tokenize(text))
        self.assertEqual(6, len(tokens))
        self._check_token(tokens[0], "2009", "名詞,数,*,*,*,*,2009,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[1], "年", "名詞,接尾,助数詞,*,*,*,年,ネン,ネン", NodeType.SYS_DICT)
        self._check_token(tokens[2], "10", "名詞,数,*,*,*,*,10,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[3], "月", "名詞,一般,*,*,*,*,月,ツキ,ツキ", NodeType.SYS_DICT)
        self._check_token(tokens[4], "16", "名詞,数,*,*,*,*,16,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[5], "日", "名詞,接尾,助数詞,*,*,*,日,ニチ,ニチ", NodeType.SYS_DICT)

        text = "マルチメディア放送（VHF-HIGH帯）「モバキャス」"
        tokens = list(Tokenizer().tokenize(text))
        self.assertEqual(11, len(tokens))
        self._check_token(
            tokens[0],
            "マルチメディア",
            "名詞,一般,*,*,*,*,マルチメディア,マルチメディア,マルチメディア",
            NodeType.SYS_DICT,
        )
        self._check_token(tokens[1], "放送", "名詞,サ変接続,*,*,*,*,放送,ホウソウ,ホーソー", NodeType.SYS_DICT)
        self._check_token(tokens[2], "（", "記号,括弧開,*,*,*,*,（,（,（", NodeType.SYS_DICT)
        self._check_token(tokens[3], "VHF", "名詞,固有名詞,組織,*,*,*,VHF,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[4], "-", "名詞,サ変接続,*,*,*,*,-,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[5], "HIGH", "名詞,一般,*,*,*,*,HIGH,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[6], "帯", "名詞,接尾,一般,*,*,*,帯,タイ,タイ", NodeType.SYS_DICT)
        self._check_token(tokens[7], "）", "記号,括弧閉,*,*,*,*,）,）,）", NodeType.SYS_DICT)
        self._check_token(tokens[8], "「", "記号,括弧開,*,*,*,*,「,「,「", NodeType.SYS_DICT)
        self._check_token(tokens[9], "モバキャス", "名詞,固有名詞,一般,*,*,*,モバキャス,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[10], "」", "記号,括弧閉,*,*,*,*,」,」,」", NodeType.SYS_DICT)

    def test_tokenize_unknown_length(self):
        # KANJI is defined as "KANJI 0 0 2" in char.def, so an unknown KANJI word has at most 2 characters.
        text = "鍮鋲鋳造"
        tokens = list(Tokenizer().tokenize(text))
        self.assertEqual(2, len(tokens))
        self._check_token(tokens[0], "鍮鋲", "名詞,一般,*,*,*,*,鍮鋲,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[1], "鋳造", "名詞,サ変接続,*,*,*,*,鋳造,チュウゾウ,チューゾー", NodeType.SYS_DICT)

        tokenizer = Tokenizer()
        cases = [
            ("鍼灸院に通う", ["鍼灸", "院", "に", "通う"]),
            ("拉麺専門店に並ぶ", ["拉麺", "専門", "店", "に", "並ぶ"]),
            ("頸椎損傷で入院した", ["頸椎", "損傷", "で", "入院", "し", "た"]),
            ("攪拌機を使う", ["攪拌", "機", "を", "使う"]),
        ]
        for text, expected_surfaces in cases:
            with self.subTest(text=text):
                tokens = list(tokenizer.tokenize(text))
                self.assertEqual(expected_surfaces, [token.surface for token in tokens])
                self.assertEqual(NodeType.UNKNOWN, tokens[0].node_type)
                self.assertEqual(NodeType.SYS_DICT, tokens[1].node_type)

        # grouped unknown words are limited by max_unknown_length.
        tokens = list(Tokenizer(max_unknown_length=3).tokenize("1234567"))
        self.assertEqual(["123", "456", "7"], [token.surface for token in tokens])

    def test_tokenize_unknown_no_baseform(self):
        text = "2009年10月16日"
        tokens = list(Tokenizer().tokenize(text, baseform_unk=False))
        self.assertEqual(6, len(tokens))
        self._check_token(tokens[0], "2009", "名詞,数,*,*,*,*,*,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[1], "年", "名詞,接尾,助数詞,*,*,*,年,ネン,ネン", NodeType.SYS_DICT)
        self._check_token(tokens[2], "10", "名詞,数,*,*,*,*,*,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[3], "月", "名詞,一般,*,*,*,*,月,ツキ,ツキ", NodeType.SYS_DICT)
        self._check_token(tokens[4], "16", "名詞,数,*,*,*,*,*,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[5], "日", "名詞,接尾,助数詞,*,*,*,日,ニチ,ニチ", NodeType.SYS_DICT)

        text = "マルチメディア放送（VHF-HIGH帯）「モバキャス」"
        tokens = list(Tokenizer().tokenize(text, baseform_unk=False))
        self.assertEqual(11, len(tokens))
        self._check_token(
            tokens[0],
            "マルチメディア",
            "名詞,一般,*,*,*,*,マルチメディア,マルチメディア,マルチメディア",
            NodeType.SYS_DICT,
        )
        self._check_token(tokens[1], "放送", "名詞,サ変接続,*,*,*,*,放送,ホウソウ,ホーソー", NodeType.SYS_DICT)
        self._check_token(tokens[2], "（", "記号,括弧開,*,*,*,*,（,（,（", NodeType.SYS_DICT)
        self._check_token(tokens[3], "VHF", "名詞,固有名詞,組織,*,*,*,*,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[4], "-", "名詞,サ変接続,*,*,*,*,*,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[5], "HIGH", "名詞,一般,*,*,*,*,*,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[6], "帯", "名詞,接尾,一般,*,*,*,帯,タイ,タイ", NodeType.SYS_DICT)
        self._check_token(tokens[7], "）", "記号,括弧閉,*,*,*,*,）,）,）", NodeType.SYS_DICT)
        self._check_token(tokens[8], "「", "記号,括弧開,*,*,*,*,「,「,「", NodeType.SYS_DICT)
        self._check_token(tokens[9], "モバキャス", "名詞,固有名詞,一般,*,*,*,*,*,*", NodeType.UNKNOWN)
        self._check_token(tokens[10], "」", "記号,括弧閉,*,*,*,*,」,」,」", NodeType.SYS_DICT)

    def test_tokenizer_rejects_user_dictionary_directories(self):
        with tempfile.TemporaryDirectory() as directory:
            for name in ("userdic", "userdic.csv"):
                with self.subTest(name=name):
                    udic = os.path.join(directory, name)
                    os.mkdir(udic)
                    with self.assertRaisesRegex(ValueError, "source user dictionary CSV"):
                        Tokenizer(udic)

    def test_tokenize_with_userdic(self):
        text = "東京スカイツリーへのお越しは、東武スカイツリーライン「とうきょうスカイツリー駅」が便利です。"
        udic_file = os.path.join(parent_dir, "tests/user_ipadic.csv")
        tokens = list(Tokenizer(udic_file).tokenize(text))
        self.assertEqual(14, len(tokens))
        self._check_token(
            tokens[0],
            "東京スカイツリー",
            "名詞,固有名詞,一般,*,*,*,東京スカイツリー,トウキョウスカイツリー,トウキョウスカイツリー",
            NodeType.USER_DICT,
        )
        self._check_token(tokens[1], "へ", "助詞,格助詞,一般,*,*,*,へ,ヘ,エ", NodeType.SYS_DICT)
        self._check_token(tokens[2], "の", "助詞,連体化,*,*,*,*,の,ノ,ノ", NodeType.SYS_DICT)
        self._check_token(tokens[3], "お越し", "名詞,一般,*,*,*,*,お越し,オコシ,オコシ", NodeType.SYS_DICT)
        self._check_token(tokens[4], "は", "助詞,係助詞,*,*,*,*,は,ハ,ワ", NodeType.SYS_DICT)
        self._check_token(tokens[5], "、", "記号,読点,*,*,*,*,、,、,、", NodeType.SYS_DICT)
        self._check_token(
            tokens[6],
            "東武スカイツリーライン",
            "名詞,固有名詞,一般,*,*,*,東武スカイツリーライン,トウブスカイツリーライン,トウブスカイツリーライン",
            NodeType.USER_DICT,
        )
        self._check_token(tokens[7], "「", "記号,括弧開,*,*,*,*,「,「,「", NodeType.SYS_DICT)
        self._check_token(
            tokens[8],
            "とうきょうスカイツリー駅",
            "名詞,固有名詞,一般,*,*,*,とうきょうスカイツリー駅,トウキョウスカイツリーエキ,トウキョウスカイツリーエキ",
            NodeType.USER_DICT,
        )
        self._check_token(tokens[9], "」", "記号,括弧閉,*,*,*,*,」,」,」", NodeType.SYS_DICT)
        self._check_token(tokens[10], "が", "助詞,格助詞,一般,*,*,*,が,ガ,ガ", NodeType.SYS_DICT)
        self._check_token(tokens[11], "便利", "名詞,形容動詞語幹,*,*,*,*,便利,ベンリ,ベンリ", NodeType.SYS_DICT)
        self._check_token(tokens[12], "です", "助動詞,*,*,*,特殊・デス,基本形,です,デス,デス", NodeType.SYS_DICT)
        self._check_token(tokens[13], "。", "記号,句点,*,*,*,*,。,。,。", NodeType.SYS_DICT)

    def test_tokenize_with_simplified_userdic(self):
        text = "東京スカイツリーへのお越しは、東武スカイツリーライン「とうきょうスカイツリー駅」が便利です。"
        udic_file = os.path.join(parent_dir, "tests/user_simpledic.csv")
        tokens = list(Tokenizer(udic_file, udic_type="simpledic").tokenize(text))
        self.assertEqual(14, len(tokens))
        self._check_token(
            tokens[0],
            "東京スカイツリー",
            "カスタム名詞,*,*,*,*,*,東京スカイツリー,トウキョウスカイツリー,トウキョウスカイツリー",
            NodeType.USER_DICT,
        )
        self._check_token(tokens[1], "へ", "助詞,格助詞,一般,*,*,*,へ,ヘ,エ", NodeType.SYS_DICT)
        self._check_token(tokens[2], "の", "助詞,連体化,*,*,*,*,の,ノ,ノ", NodeType.SYS_DICT)
        self._check_token(tokens[3], "お越し", "名詞,一般,*,*,*,*,お越し,オコシ,オコシ", NodeType.SYS_DICT)
        self._check_token(tokens[4], "は", "助詞,係助詞,*,*,*,*,は,ハ,ワ", NodeType.SYS_DICT)
        self._check_token(tokens[5], "、", "記号,読点,*,*,*,*,、,、,、", NodeType.SYS_DICT)
        self._check_token(
            tokens[6],
            "東武スカイツリーライン",
            "カスタム名詞,*,*,*,*,*,東武スカイツリーライン,トウブスカイツリーライン,トウブスカイツリーライン",
            NodeType.USER_DICT,
        )
        self._check_token(tokens[7], "「", "記号,括弧開,*,*,*,*,「,「,「", NodeType.SYS_DICT)
        self._check_token(
            tokens[8],
            "とうきょうスカイツリー駅",
            "カスタム名詞,*,*,*,*,*,とうきょうスカイツリー駅,トウキョウスカイツリーエキ,トウキョウスカイツリーエキ",
            NodeType.USER_DICT,
        )
        self._check_token(tokens[9], "」", "記号,括弧閉,*,*,*,*,」,」,」", NodeType.SYS_DICT)
        self._check_token(tokens[10], "が", "助詞,格助詞,一般,*,*,*,が,ガ,ガ", NodeType.SYS_DICT)
        self._check_token(tokens[11], "便利", "名詞,形容動詞語幹,*,*,*,*,便利,ベンリ,ベンリ", NodeType.SYS_DICT)
        self._check_token(tokens[12], "です", "助動詞,*,*,*,特殊・デス,基本形,です,デス,デス", NodeType.SYS_DICT)
        self._check_token(tokens[13], "。", "記号,句点,*,*,*,*,。,。,。", NodeType.SYS_DICT)

    def test_copy_and_pickle_token(self):
        # 東京 is in the system dictionary, 鍮鋲 is an unknown word
        for token in Tokenizer().tokenize("東京鍮鋲"):
            token.reading = "ヨミ"
            for name, clone in [
                ("copy", copy.copy(token)),
                ("deepcopy", copy.deepcopy(token)),
                ("pickle", pickle.loads(pickle.dumps(token))),
            ]:
                with self.subTest(surface=token.surface, method=name):
                    self.assertEqual(str(token), str(clone))
                    self.assertEqual(token.node_type, clone.node_type)

    def test_token_unknown_attribute(self):
        token = next(iter(Tokenizer().tokenize("東京")))
        self.assertFalse(hasattr(token, "no_such_attribute"))
        with self.assertRaises(AttributeError):
            token.no_such_attribute

    def test_tokenize_userdic_suppresses_unknown(self):
        # KANJI is defined as "KANJI 0 0 2" in char.def, so unknown words must not be generated where a dictionary
        # word is found, whichever dictionary it comes from. 侏羅 is not in the built-in dictionary.
        with tempfile.TemporaryDirectory() as tmpdir:
            udic_file = os.path.join(tmpdir, "userdic.csv")
            with open(udic_file, "w", encoding="utf-8") as f:
                f.write("侏羅,1288,1288,15000,名詞,固有名詞,一般,*,*,*,侏羅,ジュラ,ジュラ\n")
            tokenizer = Tokenizer(udic_file)
        tokens = list(tokenizer.tokenize("侏羅"))
        self.assertEqual(1, len(tokens))
        self._check_token(tokens[0], "侏羅", "名詞,固有名詞,一般,*,*,*,侏羅,ジュラ,ジュラ", NodeType.USER_DICT)

        # KATAKANA is defined as "KATAKANA 1 1 2", so unknown words are still generated.
        tokens = list(tokenizer.tokenize("モバキャス"))
        self.assertEqual(["モバキャス"], [token.surface for token in tokens])
        self.assertEqual(NodeType.UNKNOWN, tokens[0].node_type)

    def test_tokenize_large_text(self):
        with open("tests/text_lemon.txt", encoding="utf-8") as f:
            text = f.read()
            Tokenizer().tokenize(text)

    def test_tokenize_large_text2(self):
        with open("tests/text_large.txt", encoding="utf-8") as f:
            text = f.read().strip()
        # Leave just the first character of その他 in the first buffer (issue #36).
        prefix = "あ" * (Tokenizer.MAX_CHUNK_SIZE - 1 - text.index("その他"))
        text = prefix + text
        tokenizer = Tokenizer()
        surfaces = [token.surface for token in tokenizer.tokenize(text)]
        self.assertEqual("".join(surfaces), text)
        self.assertEqual(surfaces[-1], "その他")
        self.assertEqual(list(tokenizer.tokenize(text, wakati=True)), surfaces)

    def test_repeated_chunk_boundaries(self):
        text = "その他" * Tokenizer.MAX_CHUNK_SIZE
        surfaces = list(Tokenizer().tokenize(text, wakati=True))
        self.assertEqual(surfaces, ["その他"] * Tokenizer.MAX_CHUNK_SIZE)

    def test_unknown_word_fills_buffer(self):
        text = "x" * (Tokenizer.MAX_CHUNK_SIZE + 1)
        surfaces = list(Tokenizer().tokenize(text, wakati=True))
        self.assertEqual("".join(surfaces), text)
        self.assertEqual(len(surfaces[0]), Tokenizer.MAX_CHUNK_SIZE)

    def test_tokenize_large_text3(self):
        with open("tests/text_large_nonjp.txt", encoding="utf-8") as f:
            text = f.read()
            Tokenizer().tokenize(text)

    def test_tokenize_wakati(self):
        text = "すもももももももものうち"
        tokens = list(Tokenizer(wakati=True).tokenize(text, wakati=True))
        self.assertEqual(7, len(tokens))
        self.assertEqual(tokens[0], "すもも")
        self.assertEqual(tokens[1], "も")
        self.assertEqual(tokens[2], "もも")
        self.assertEqual(tokens[3], "も")
        self.assertEqual(tokens[4], "もも")
        self.assertEqual(tokens[5], "の")
        self.assertEqual(tokens[6], "うち")

    def test_tokenize_with_userdic_wakati(self):
        text = "東京スカイツリーへのお越しは、東武スカイツリーライン「とうきょうスカイツリー駅」が便利です。"
        udic_file = os.path.join(parent_dir, "tests/user_ipadic.csv")
        tokens = list(Tokenizer(udic_file, wakati=True).tokenize(text, wakati=True))
        self.assertEqual(14, len(tokens))
        self.assertEqual(tokens[0], "東京スカイツリー")
        self.assertEqual(tokens[1], "へ")
        self.assertEqual(tokens[2], "の")
        self.assertEqual(tokens[3], "お越し")
        self.assertEqual(tokens[4], "は")
        self.assertEqual(tokens[5], "、")
        self.assertEqual(tokens[6], "東武スカイツリーライン")
        self.assertEqual(tokens[7], "「")
        self.assertEqual(tokens[8], "とうきょうスカイツリー駅")
        self.assertEqual(tokens[9], "」")
        self.assertEqual(tokens[10], "が")
        self.assertEqual(tokens[11], "便利")
        self.assertEqual(tokens[12], "です")
        self.assertEqual(tokens[13], "。")

    def test_tokenize_wakati_mode_only(self):
        text = "すもももももももものうち"
        tokens = list(Tokenizer(wakati=True).tokenize(text, wakati=False))
        # 'wakati = True' parameter is ignored.
        self.assertEqual(7, len(tokens))
        self.assertEqual(tokens[0], "すもも")
        self.assertEqual(tokens[1], "も")
        self.assertEqual(tokens[2], "もも")
        self.assertEqual(tokens[3], "も")
        self.assertEqual(tokens[4], "もも")
        self.assertEqual(tokens[5], "の")
        self.assertEqual(tokens[6], "うち")

    def test_tokenize_dotfile(self):
        text = "すもももももももものうち"
        dotfile = os.path.join(parent_dir, "tests/lattice.gv")
        if os.path.exists(dotfile):
            os.remove(dotfile)

        list(Tokenizer().tokenize(text, dotfile=dotfile))
        with open(dotfile, encoding="utf-8") as f:
            dot = f.read()

        expected_dotfile = os.path.join(parent_dir, "tests/data/lattice.gv")
        with open(expected_dotfile, encoding="utf-8") as f:
            expected_dot = f.read()

        self.assertEqual(canonicalize_dotfile(expected_dot), canonicalize_dotfile(dot))

    def test_tokenize_dotfile_large_text(self):
        dotfile = os.path.join(parent_dir, "tests/lattice_must_not_exist.gv")
        if os.path.exists(dotfile):
            os.remove(dotfile)

        with open("tests/text_lemon.txt", encoding="utf-8") as f:
            text = f.read()
            list(Tokenizer().tokenize(text, dotfile=dotfile))
        self.assertFalse(os.path.exists(dotfile))

    def test_mmap_open_files(self):
        def open_dict_files():
            p = psutil.Process()
            open_dict_files = len(list(filter(lambda x: x.path.find("janome/sysdic") >= 0, p.open_files())))

        fp_count = open_dict_files()

        tokenizers = []
        for i in range(100):
            tokenizers.append(Tokenizer(mmap=True))

        self.assertEqual(100, len(tokenizers))
        self.assertEqual(fp_count, open_dict_files())

    def _check_token(self, token, surface, detail, node_type):
        self.assertEqual(surface, token.surface)
        self.assertEqual(
            detail,
            ",".join(
                [token.part_of_speech, token.infl_type, token.infl_form, token.base_form, token.reading, token.phonetic]
            ),
        )
        self.assertEqual(surface + "\t" + detail, str(token))
        self.assertEqual(node_type, token.node_type)


if __name__ == "__main__":
    unittest.main()
