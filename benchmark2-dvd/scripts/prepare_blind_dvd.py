"""
prepare_blind_dvd.py
Tạo tập dữ liệu ẩn danh toàn diện (Multi-file Blind Dataset) cho Benchmark 2 — Damn Vulnerable DeFi v4.1.0:
1. Ẩn danh thư mục thành challenge_01/ .. challenge_18/ (loại bỏ 100% README.md, test/, CHANGELOG.md).
2. Đổi tên file in-scope thành contract_01.sol, contract_02.sol... và file dùng chung thành shared_01.sol...
3. Xóa 100% comment (//..., /*...*/) nhưng giữ nguyên tuyệt đối số dòng (line-preserving).
4. Thay thế tất định toàn bộ tên contract, token, symbol và biến đặc trưng của Damn Vulnerable DeFi
   trên từng dòng (không làm lệch bất kỳ số dòng nào) để chống rò rỉ nhãn / memorization cho LLM.
5. Kiểm định tự động: 100% bảo toàn số dòng và 0 dấu vết từ khóa DVD trong toàn bộ tập blind.
"""

import json
import os
import re
import shutil

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
GROUND_TRUTH_FILE = os.path.join(BASE_DIR, "ground_truth_dvd18.json")
BLIND_ROOT = os.path.join(BASE_DIR, "dataset_dvd18_blind")
MAPPING_FILE = os.path.join(BASE_DIR, "blind_mapping_dvd18.json")

# Lexer regex: khớp string literal trước để không cắt nhầm // hoặc /* bên trong chuỗi
TOKEN_PATTERN = re.compile(
    r'"(?:\\.|[^"\\])*"'
    r"|'(?:\\.|[^'\\])*'"
    r"|//[^\r\n]*"
    r"|/\*[\s\S]*?\*/"
)

# Bảng thay thế chuỗi literal đặc trưng trước
STRING_REPLACEMENTS = [
    ("Too Damn Valuable Token", "Vault Share Token"),
    ("Damn Valuable Staked Token", "Protocol Staked Token"),
    ("DamnValuableVotes", "GovernanceVotesToken"),
    ("DamnValuableToken", "ProtocolToken"),
    ("DamnValuableNFT", "ProtocolNFT"),
    ("BasicForwarder", "TrustedForwarder"),
    ('"DVNFT"', '"PNFT"'),
    ('"stDVT"', '"stPTK"'),
    ('"tDVT"', '"vPTK"'),
    ('"DVV"', '"GVT"'),
    ('"DVT"', '"PTK"'),
]

# Bảng ẩn danh định danh (sắp xếp từ dài -> ngắn, khớp theo ranh giới từ \b)
IDENTIFIER_MAP = {
    # Shared contracts & helpers
    "DamnValuableStaking": "ProtocolStaking",
    "DamnValuableVotes": "GovernanceVotesToken",
    "DamnValuableToken": "ProtocolToken",
    "DamnValuableNFT": "ProtocolNFT",
    "_toDVT": "_toPTK",
    "_dvt": "_ptk",
    # 1. unstoppable
    "UnstoppableVault": "TokenizedFlashVault",
    "UnstoppableMonitor": "VaultHealthMonitor",
    # 2. naive-receiver
    "NaiveReceiverPool": "MetaFlashPool",
    "FlashLoanReceiver": "BorrowerVault",
    "BasicForwarder": "TrustedForwarder",
    # 3. truster
    "TrusterLenderPool": "PoolFlashLender",
    # 4. side-entrance
    "SideEntranceLenderPool": "EthFlashPool",
    # 5. the-rewarder
    "TheRewarderDistributor": "MerkleBatchDistributor",
    # 6. selfie
    "ISimpleGovernance": "ITokenGovernance",
    "SimpleGovernance": "TokenGovernance",
    "SelfiePool": "GovFlashPool",
    # 7. compromised
    "TrustfulOracleInitializer": "PriceFeedInitializer",
    "NewTrustfulOracle": "NewMedianPriceFeed",
    "TrustfulOracle": "MedianPriceFeed",
    "Exchange": "NFTAutomatedMarket",
    # 8-9-14. puppet v1/v2/v3
    "PuppetV3Pool": "TwapCollateralPool",
    "PuppetV2Pool": "PairCollateralPool",
    "PuppetPool": "SpotCollateralPool",
    # 10. free-rider
    "FreeRiderNFTMarketplace": "BatchNFTMarket",
    "FreeRiderRecoveryManager": "EscrowBountyManager",
    # 11. backdoor
    "WalletRegistry": "AccountRewardRegistry",
    # 12. climber
    "ClimberTimelockBase": "VaultTimelockBase",
    "ClimberTimelock": "VaultTimelock",
    "ClimberVault": "UpgradeableAssetVault",
    "ClimberConstants": "TimelockConstants",
    "ClimberErrors": "TimelockErrors",
    # 13. wallet-mining
    "AuthorizerUpgradeable": "RoleGuardUpgradeable",
    "AuthorizerFactory": "GuardProxyFactory",
    "TransparentProxy": "ManagedProxy",
    "WalletDeployer": "ProxyIncentiveDeployer",
    # 15. abi-smuggling
    "SelfAuthorizedVault": "ActionGatedVault",
    "AuthorizedExecutor": "SelectorExecutor",
    # 16. shards
    "IShardsNFTMarketplace": "IFractionalNFTMarket",
    "ShardsNFTMarketplace": "FractionalNFTMarket",
    "ShardsFeeVault": "MarketFeeVault",
    # 17. curvy-puppet
    "CurvyPuppetLending": "PoolLPLending",
    "CurvyPuppetOracle": "AssetPriceOracle",
    # 18. withdrawal
    "L2MessageStore": "OriginMessageLog",
    "L1Forwarder": "CrossChainForwarder",
    "TokenBridge": "AssetBridgeVault",
    "L1Gateway": "BridgeRootGateway",
    "L2Handler": "OriginMessageSender",
}

FORBIDDEN_LEAK_SUBSTRINGS = [
    "damnvulnerable",
    "damn valuable",
    "damnvaluable",
    "unstoppable",
    "naivereceiver",
    "truster",
    "sideentrance",
    "rewarder",
    "selfie",
    "trustfuloracle",
    "puppet",
    "freerider",
    "climber",
    "smuggling",
    "curvypuppet",
    "shardsnft",
    "shardsfee",
]


def strip_comments_preserve_lines(source: str) -> str:
    """Xóa toàn bộ comment Solidity (// và /* */) nhưng giữ nguyên 100% số dòng."""
    def replacer(match: re.Match) -> str:
        token = match.group(0)
        if token.startswith('"') or token.startswith("'"):
            return token
        if token.startswith("//"):
            return ""
        return "\n" * token.count("\n")

    normalized = source.replace("\r\n", "\n").replace("\r", "\n")
    return TOKEN_PATTERN.sub(replacer, normalized)


def sanitize_code_preserve_lines(cleaned_code: str, local_import_map: dict[str, str]) -> str:
    """Thay thế đường dẫn import nội bộ, chuỗi đặc trưng và tên contract mà không đổi số dòng."""
    out = cleaned_code

    # 1. Thay thế đường dẫn import nội bộ về tên file blind (./contract_XX.sol hoặc ./shared_XX.sol)
    def replace_import(m: re.Match) -> str:
        prefix, imp_path, suffix = m.group(1), m.group(2), m.group(3)
        basename = os.path.basename(imp_path)
        if basename in local_import_map:
            return f'{prefix}./{local_import_map[basename]}{suffix}'
        return m.group(0)

    out = re.sub(r'(from\s+["\'])(\.[^"\']+)(["\'])', replace_import, out)

    # 2. Thay thế các string literal đặc trưng
    for old_s, new_s in STRING_REPLACEMENTS:
        out = out.replace(old_s, new_s)

    # 3. Thay thế định danh theo word boundary (từ dài tới ngắn)
    sorted_keys = sorted(IDENTIFIER_MAP.keys(), key=len, reverse=True)
    id_pattern = re.compile(r"\b(" + "|".join(re.escape(k) for k in sorted_keys) + r")\b")
    out = id_pattern.sub(lambda m: IDENTIFIER_MAP[m.group(0)], out)

    return out


def main():
    with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
        gt_data = json.load(f)

    if os.path.exists(BLIND_ROOT):
        shutil.rmtree(BLIND_ROOT)
    os.makedirs(BLIND_ROOT, exist_ok=True)

    challenges_mapping = []
    leaked_warnings = []
    total_blind_files = 0

    for ch in gt_data["challenges"]:
        ch_idx = ch["id"]
        blind_ch_id = f"challenge_{ch_idx:02d}"
        blind_ch_dir = os.path.join(BLIND_ROOT, blind_ch_id)
        os.makedirs(blind_ch_dir, exist_ok=True)

        # Xây bảng ánh xạ basename -> blind filename trong phạm vi challenge này
        local_import_map = {}
        file_entries = []

        for f_idx, rel_path in enumerate(ch["files"], start=1):
            blind_fname = f"contract_{f_idx:02d}.sol"
            local_import_map[os.path.basename(rel_path)] = blind_fname
            file_entries.append((rel_path, blind_fname, True))

        # Gồm cả các shared file liên đới (vd DamnValuableStaking import DamnValuableToken)
        shared_list = list(ch.get("shared_imports", []))
        if "src/DamnValuableStaking.sol" in shared_list and "src/DamnValuableToken.sol" not in shared_list:
            shared_list.insert(0, "src/DamnValuableToken.sol")

        for s_idx, rel_path in enumerate(shared_list, start=1):
            blind_fname = f"shared_{s_idx:02d}.sol"
            local_import_map[os.path.basename(rel_path)] = blind_fname
            file_entries.append((rel_path, blind_fname, False))

        mapped_files = []
        for rel_path, blind_fname, is_in_scope in file_entries:
            src_abs = os.path.join(BASE_DIR, rel_path.replace("/", os.sep))
            with open(src_abs, "r", encoding="utf-8") as src_f:
                orig = src_f.read().replace("\r\n", "\n").replace("\r", "\n")

            no_comments = strip_comments_preserve_lines(orig)
            blind_code = sanitize_code_preserve_lines(no_comments, local_import_map)

            assert orig.count("\n") == blind_code.count("\n"), (
                f"Lệch số dòng ở {rel_path}: gốc {orig.count(chr(10))} != blind {blind_code.count(chr(10))}"
            )

            low_code = blind_code.lower()
            for marker in FORBIDDEN_LEAK_SUBSTRINGS:
                if marker in low_code:
                    leaked_warnings.append((blind_ch_id, blind_fname, rel_path, marker))

            dst_abs = os.path.join(blind_ch_dir, blind_fname)
            with open(dst_abs, "w", encoding="utf-8", newline="\n") as dst_f:
                dst_f.write(blind_code)

            total_blind_files += 1
            mapped_files.append(
                {
                    "blind_file": blind_fname,
                    "blind_rel_path": f"dataset_dvd18_blind/{blind_ch_id}/{blind_fname}",
                    "original_path": rel_path,
                    "is_in_scope": is_in_scope,
                    "num_lines": len(orig.split("\n")),
                }
            )

        challenges_mapping.append(
            {
                "id": ch_idx,
                "blind_challenge": blind_ch_id,
                "blind_dir": f"dataset_dvd18_blind/{blind_ch_id}",
                "original_challenge": ch["challenge"],
                "title": ch["title"],
                "pragma": ch["pragma"],
                "files": mapped_files,
                "vulnerabilities": ch["vulnerabilities"],
            }
        )

    mapping_payload = {
        "dataset": gt_data["dataset"],
        "total_challenges": len(challenges_mapping),
        "identifier_map": IDENTIFIER_MAP,
        "challenges": challenges_mapping,
    }

    with open(MAPPING_FILE, "w", encoding="utf-8") as f:
        json.dump(mapping_payload, f, indent=2, ensure_ascii=False)

    print(f"Đã tạo thành công {len(challenges_mapping)}/18 blind challenges ({total_blind_files} files) tại: '{BLIND_ROOT}'")
    print(f"Đã lưu bảng ánh xạ ngoài thư mục quét tại: '{MAPPING_FILE}'")
    if leaked_warnings:
        print("CẢNH BÁO rò rỉ từ khóa:", leaked_warnings)
        raise AssertionError(f"Phát hiện rò rỉ từ khóa trong tập blind: {leaked_warnings}")
    else:
        print("Kiểm định tự động PASS: 100% khớp số dòng gốc, 0 dấu vết tên bài/contract Damn Vulnerable DeFi.")


if __name__ == "__main__":
    main()
