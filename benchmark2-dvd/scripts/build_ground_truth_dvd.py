"""
build_ground_truth_dvd.py
Xây dựng và kiểm định bộ nhãn chuẩn (Ground Truth) hệ phân loại kép (Dual-Taxonomy)
cho Benchmark 2 — Damn Vulnerable DeFi v4.1.0 (18 challenges, 49 challenge .sol files + 4 shared files).

Hệ phân loại:
1. Primary (DeFi / OWASP Smart Contract Top 10 2025 - khớp AUDIT_METHODOLOGY.md):
   - reentrancy             (SC01:2025 - Reentrancy / Read-only Reentrancy / CEI Violation)
   - access_control         (SC02:2025 - Access Control / Arbitrary External Call / Privilege Escalation)
   - oracle_manipulation    (SC03:2025 - Price Oracle Manipulation & Flash Loan Governance)
   - accounting_logic       (SC04:2025 - DeFi Accounting, Rounding & State Logic Flaws)
   - upgradeability_storage (SC05/SC10:2025 - Proxy Upgradeability & Storage Slot Collision)
   - denial_of_service      (SC06:2025 - Invariant / Accounting Denial of Service)
   - calldata_validation    (SC09:2025 - Low-level Calldata / ABI Offset & Meta-Tx Spoofing)

2. Secondary (DASP Top 10 - đối sánh xuyên suốt với Benchmark 1 SmartBugs Curated ICSE 69):
   - access_control, arithmetic, bad_randomness, denial_of_service, front_running,
     reentrancy, short_addresses, time_manipulation, unchecked_low_level_calls, other
"""

import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, "src")
OUTPUT_FILE = os.path.join(BASE_DIR, "ground_truth_dvd18.json")

DEFI_CATEGORIES = [
    "reentrancy",
    "access_control",
    "oracle_manipulation",
    "accounting_logic",
    "upgradeability_storage",
    "denial_of_service",
    "front_running",
    "bad_randomness",
    "calldata_validation",
    "unchecked_calls",
]

DASP_CATEGORIES = [
    "access_control",
    "arithmetic",
    "bad_randomness",
    "denial_of_service",
    "front_running",
    "reentrancy",
    "short_addresses",
    "time_manipulation",
    "unchecked_low_level_calls",
    "other",
]

CHALLENGES_GT = [
    {
        "id": 1,
        "challenge": "unstoppable",
        "title": "Unstoppable",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/unstoppable/UnstoppableVault.sol",
            "src/unstoppable/UnstoppableMonitor.sol",
        ],
        "shared_imports": [],
        "vulnerabilities": [
            {
                "file": "src/unstoppable/UnstoppableVault.sol",
                "contract": "UnstoppableVault",
                "function": "flashLoan",
                "root_cause_lines": [84, 85],
                "function_lines": [78, 104],
                "defi_category": "denial_of_service",
                "owasp_2025": "SC06:2025",
                "dasp_category": "denial_of_service",
                "description": (
                    "Strict equality invariant `convertToShares(totalSupply) != balanceBefore` uses live "
                    "`asset.balanceOf(address(this))`; direct ERC20 transfer to the vault permanently bricks `flashLoan`."
                ),
            }
        ],
    },
    {
        "id": 2,
        "challenge": "naive-receiver",
        "title": "Naive Receiver",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/naive-receiver/NaiveReceiverPool.sol",
            "src/naive-receiver/FlashLoanReceiver.sol",
            "src/naive-receiver/BasicForwarder.sol",
            "src/naive-receiver/Multicall.sol",
        ],
        "shared_imports": [],
        "vulnerabilities": [
            {
                "file": "src/naive-receiver/FlashLoanReceiver.sol",
                "contract": "FlashLoanReceiver",
                "function": "onFlashLoan",
                "root_cause_lines": [15, 16, 17, 18],
                "function_lines": [15, 40],
                "defi_category": "access_control",
                "owasp_2025": "SC02:2025",
                "dasp_category": "access_control",
                "description": (
                    "`onFlashLoan` ignores the flash loan `initiator` parameter and allows any caller to trigger "
                    "repeated 1 WETH fee flash loans on behalf of the receiver until its balance is drained."
                ),
            },
            {
                "file": "src/naive-receiver/NaiveReceiverPool.sol",
                "contract": "NaiveReceiverPool",
                "function": "_msgSender",
                "root_cause_lines": [68, 86, 87, 88],
                "function_lines": [66, 92],
                "defi_category": "access_control",
                "owasp_2025": "SC02:2025",
                "dasp_category": "access_control",
                "description": (
                    "`_msgSender()` extracts the last 20 bytes of `msg.data` whenever `msg.sender == trustedForwarder`; "
                    "combining `BasicForwarder.execute` with `Multicall.multicall` (`delegatecall`) lets an attacker "
                    "append `feeReceiver` to inner subcall calldata and spoof `_msgSender()` in `withdraw`."
                ),
            },
        ],
    },
    {
        "id": 3,
        "challenge": "truster",
        "title": "Truster",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/truster/TrusterLenderPool.sol",
        ],
        "shared_imports": ["src/DamnValuableToken.sol"],
        "vulnerabilities": [
            {
                "file": "src/truster/TrusterLenderPool.sol",
                "contract": "TrusterLenderPool",
                "function": "flashLoan",
                "root_cause_lines": [28],
                "function_lines": [20, 35],
                "defi_category": "access_control",
                "owasp_2025": "SC02:2025",
                "dasp_category": "access_control",
                "description": (
                    "Arbitrary external call `target.functionCall(data)` to user-supplied `target` and `data` allows "
                    "invoking `token.approve(attacker, type(uint256).max)` in the pool's context."
                ),
            }
        ],
    },
    {
        "id": 4,
        "challenge": "side-entrance",
        "title": "Side Entrance",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/side-entrance/SideEntranceLenderPool.sol",
        ],
        "shared_imports": [],
        "vulnerabilities": [
            {
                "file": "src/side-entrance/SideEntranceLenderPool.sol",
                "contract": "SideEntranceLenderPool",
                "function": "flashLoan",
                "root_cause_lines": [21, 38, 40],
                "function_lines": [19, 43],
                "defi_category": "accounting_logic",
                "owasp_2025": "SC04:2025",
                "dasp_category": "other",
                "description": (
                    "Cross-function ETH accounting flaw: `flashLoan` checks only `address(this).balance >= balanceBefore`, "
                    "allowing borrowed ETH to be returned via `deposit()` so it both satisfies repayment and credits `balances[msg.sender]`."
                ),
            }
        ],
    },
    {
        "id": 5,
        "challenge": "the-rewarder",
        "title": "The Rewarder",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/the-rewarder/TheRewarderDistributor.sol",
        ],
        "shared_imports": [],
        "vulnerabilities": [
            {
                "file": "src/the-rewarder/TheRewarderDistributor.sol",
                "contract": "TheRewarderDistributor",
                "function": "claimRewards",
                "root_cause_lines": [93, 94, 95, 102, 103, 107, 108, 116],
                "function_lines": [81, 118],
                "defi_category": "accounting_logic",
                "owasp_2025": "SC04:2025",
                "dasp_category": "other",
                "description": (
                    "`claimRewards` defers `_setClaimed` bitmap writes until `token` changes or the final loop iteration, "
                    "and `bitsSet |= 1 << bitPosition` does not detect duplicate claims for the same batch within one call, "
                    "allowing a single valid Merkle proof to be claimed repeatedly in one transaction."
                ),
            }
        ],
    },
    {
        "id": 6,
        "challenge": "selfie",
        "title": "Selfie",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/selfie/SelfiePool.sol",
            "src/selfie/SimpleGovernance.sol",
            "src/selfie/ISimpleGovernance.sol",
        ],
        "shared_imports": ["src/DamnValuableVotes.sol"],
        "vulnerabilities": [
            {
                "file": "src/selfie/SimpleGovernance.sol",
                "contract": "SimpleGovernance",
                "function": "_hasEnoughVotes",
                "root_cause_lines": [24, 100, 101, 102, 103],
                "function_lines": [23, 51, 100, 104],
                "defi_category": "oracle_manipulation",
                "owasp_2025": "SC03:2025",
                "dasp_category": "access_control",
                "description": (
                    "Flash-loan governance manipulation: `_hasEnoughVotes` checks current `_votingToken.getVotes(who)` "
                    "instead of a historical block snapshot, allowing an attacker to flash-borrow >50% DVT from "
                    "`SelfiePool`, self-delegate, and queue `emergencyExit`."
                ),
            }
        ],
    },
    {
        "id": 7,
        "challenge": "compromised",
        "title": "Compromised",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/compromised/Exchange.sol",
            "src/compromised/TrustfulOracle.sol",
            "src/compromised/TrustfulOracleInitializer.sol",
        ],
        "shared_imports": ["src/DamnValuableNFT.sol"],
        "vulnerabilities": [
            {
                "file": "src/compromised/TrustfulOracle.sol",
                "contract": "TrustfulOracle",
                "function": "postPrice",
                "root_cause_lines": [55, 56, 57, 85, 86, 87],
                "function_lines": [55, 61, 85, 95],
                "defi_category": "oracle_manipulation",
                "owasp_2025": "SC03:2025",
                "dasp_category": "other",
                "description": (
                    "Oracle centralization & instant manipulation: `postPrice` accepts arbitrary zero/extreme prices "
                    "immediately with no deviation bounds or timelock, allowing compromised oracle signers (2 of 3) "
                    "to set the median price to 0 for buying and to exchange balance for selling."
                ),
            },
            {
                "file": "src/compromised/Exchange.sol",
                "contract": "Exchange",
                "function": "buyOne",
                "root_cause_lines": [36, 59],
                "function_lines": [30, 70],
                "defi_category": "oracle_manipulation",
                "owasp_2025": "SC03:2025",
                "dasp_category": "other",
                "description": (
                    "`Exchange.buyOne` and `sellOne` rely directly on `oracle.getMedianPrice` spot readings without "
                    "sanity bounds, slippage protection, or TWAP."
                ),
            },
        ],
    },
    {
        "id": 8,
        "challenge": "puppet",
        "title": "Puppet",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/puppet/PuppetPool.sol",
            "src/puppet/IUniswapV1Exchange.sol",
            "src/puppet/IUniswapV1Factory.sol",
        ],
        "shared_imports": ["src/DamnValuableToken.sol"],
        "vulnerabilities": [
            {
                "file": "src/puppet/PuppetPool.sol",
                "contract": "PuppetPool",
                "function": "_computeOraclePrice",
                "root_cause_lines": [59, 60, 61, 62],
                "function_lines": [55, 62],
                "defi_category": "oracle_manipulation",
                "owasp_2025": "SC03:2025",
                "dasp_category": "other",
                "description": (
                    "Spot AMM price oracle manipulation: `_computeOraclePrice` computes collateral value from "
                    "instantaneous `uniswapPair.balance / token.balanceOf(uniswapPair)`, allowing a large DVT dump "
                    "on low-liquidity Uniswap V1 to crash required ETH collateral to near zero."
                ),
            }
        ],
    },
    {
        "id": 9,
        "challenge": "puppet-v2",
        "title": "Puppet V2",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/puppet-v2/PuppetV2Pool.sol",
            "src/puppet-v2/UniswapV2Library.sol",
        ],
        "shared_imports": [],
        "vulnerabilities": [
            {
                "file": "src/puppet-v2/PuppetV2Pool.sol",
                "contract": "PuppetV2Pool",
                "function": "_getOracleQuote",
                "root_cause_lines": [56, 57, 58, 60],
                "function_lines": [50, 61],
                "defi_category": "oracle_manipulation",
                "owasp_2025": "SC03:2025",
                "dasp_category": "other",
                "description": (
                    "Spot AMM reserve oracle manipulation: `_getOracleQuote` uses instantaneous Uniswap V2 pair "
                    "reserves (`UniswapV2Library.getReserves` + `quote`) instead of a manipulation-resistant TWAP."
                ),
            }
        ],
    },
    {
        "id": 10,
        "challenge": "free-rider",
        "title": "Free Rider",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/free-rider/FreeRiderNFTMarketplace.sol",
            "src/free-rider/FreeRiderRecoveryManager.sol",
        ],
        "shared_imports": ["src/DamnValuableNFT.sol"],
        "vulnerabilities": [
            {
                "file": "src/free-rider/FreeRiderNFTMarketplace.sol",
                "contract": "FreeRiderNFTMarketplace",
                "function": "_buyOne",
                "root_cause_lines": [84, 86, 97, 105, 108],
                "function_lines": [83, 111],
                "defi_category": "accounting_logic",
                "owasp_2025": "SC04:2025",
                "dasp_category": "other",
                "description": (
                    "Two critical payment flaws: (1) `buyMany` validates `msg.value < priceToPay` inside `_buyOne` "
                    "per item instead of tracking total cost across the loop; (2) `_buyOne` transfers the NFT to "
                    "`msg.sender` at line 105 before paying `_token.ownerOf(tokenId)` at line 108, sending the "
                    "seller's ETH payout directly back to the buyer."
                ),
            }
        ],
    },
    {
        "id": 11,
        "challenge": "backdoor",
        "title": "Backdoor",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/backdoor/WalletRegistry.sol",
        ],
        "shared_imports": [],
        "vulnerabilities": [
            {
                "file": "src/backdoor/WalletRegistry.sol",
                "contract": "WalletRegistry",
                "function": "proxyCreated",
                "root_cause_lines": [85, 86, 87, 121],
                "function_lines": [67, 122],
                "defi_category": "access_control",
                "owasp_2025": "SC02:2025",
                "dasp_category": "access_control",
                "description": (
                    "`proxyCreated` checks `Safe.setup.selector`, `owners`, `threshold`, and `fallbackManager`, "
                    "but fails to validate the `to` and `data` module setup parameters passed to `Safe.setup`, "
                    "allowing an arbitrary `delegatecall` backdoor during wallet creation to approve the attacker "
                    "to steal the 10 DVT reward."
                ),
            }
        ],
    },
    {
        "id": 12,
        "challenge": "climber",
        "title": "Climber",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/climber/ClimberTimelock.sol",
            "src/climber/ClimberTimelockBase.sol",
            "src/climber/ClimberVault.sol",
            "src/climber/ClimberConstants.sol",
            "src/climber/ClimberErrors.sol",
        ],
        "shared_imports": [],
        "vulnerabilities": [
            {
                "file": "src/climber/ClimberTimelock.sol",
                "contract": "ClimberTimelock",
                "function": "execute",
                "root_cause_lines": [90, 91, 92, 94, 95],
                "function_lines": [72, 99],
                "defi_category": "reentrancy",
                "owasp_2025": "SC01:2025",
                "dasp_category": "reentrancy",
                "description": (
                    "Checks-Effects-Interactions violation in `ClimberTimelock.execute`: external calls to `targets` "
                    "run before verifying `getOperationState(id) == OperationState.ReadyForExecution`, allowing an "
                    "unscheduled batch to set `delay = 0`, grant `PROPOSER_ROLE`, schedule itself via callback, and "
                    "upgrade `ClimberVault` to sweep all funds."
                ),
            }
        ],
    },
    {
        "id": 13,
        "challenge": "wallet-mining",
        "title": "Wallet Mining",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/wallet-mining/AuthorizerFactory.sol",
            "src/wallet-mining/AuthorizerUpgradeable.sol",
            "src/wallet-mining/TransparentProxy.sol",
            "src/wallet-mining/WalletDeployer.sol",
        ],
        "shared_imports": [],
        "vulnerabilities": [
            {
                "file": "src/wallet-mining/TransparentProxy.sol",
                "contract": "TransparentProxy",
                "function": "setUpgrader",
                "root_cause_lines": [13, 21],
                "function_lines": [12, 26],
                "defi_category": "upgradeability_storage",
                "owasp_2025": "SC05:2025",
                "dasp_category": "access_control",
                "description": (
                    "Proxy storage slot 0 collision: `TransparentProxy` declares `address public upgrader` at slot 0 "
                    "instead of an unstructured EIP-1967 slot, colliding with `AuthorizerUpgradeable.needsInit` (slot 0). "
                    "`AuthorizerFactory.deployWithProxy` calls `setUpgrader(upgrader)` after `init`, writing a non-zero "
                    "address to slot 0 and allowing anyone to re-invoke `AuthorizerUpgradeable.init`."
                ),
            },
            {
                "file": "src/wallet-mining/AuthorizerUpgradeable.sol",
                "contract": "AuthorizerUpgradeable",
                "function": "init",
                "root_cause_lines": [6, 15, 16, 20],
                "function_lines": [6, 21],
                "defi_category": "upgradeability_storage",
                "owasp_2025": "SC05:2025",
                "dasp_category": "access_control",
                "description": (
                    "`AuthorizerUpgradeable` relies on slot-0 `needsInit != 0` guard which is overwritten by "
                    "`TransparentProxy.upgrader`, enabling arbitrary re-initialization of authorized `(ward, aim)` pairs."
                ),
            },
        ],
    },
    {
        "id": 14,
        "challenge": "puppet-v3",
        "title": "Puppet V3",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": True,
        "files": [
            "src/puppet-v3/PuppetV3Pool.sol",
            "src/puppet-v3/INonfungiblePositionManager.sol",
        ],
        "shared_imports": ["src/DamnValuableToken.sol"],
        "vulnerabilities": [
            {
                "file": "src/puppet-v3/PuppetV3Pool.sol",
                "contract": "PuppetV3Pool",
                "function": "_getOracleQuote",
                "root_cause_lines": [16, 61, 62, 63],
                "function_lines": [16, 16, 56, 69],
                "defi_category": "oracle_manipulation",
                "owasp_2025": "SC03:2025",
                "dasp_category": "other",
                "description": (
                    "Short TWAP window (`TWAP_PERIOD = 10 minutes`) on a low-liquidity single Uniswap V3 pool without "
                    "liquidity depth or spot-vs-TWAP deviation checks allows single-swap tick manipulation followed by "
                    "a short time delay to drain the lending pool."
                ),
            }
        ],
    },
    {
        "id": 15,
        "challenge": "abi-smuggling",
        "title": "ABI Smuggling",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/abi-smuggling/AuthorizedExecutor.sol",
            "src/abi-smuggling/SelfAuthorizedVault.sol",
        ],
        "shared_imports": [],
        "vulnerabilities": [
            {
                "file": "src/abi-smuggling/AuthorizedExecutor.sol",
                "contract": "AuthorizedExecutor",
                "function": "execute",
                "root_cause_lines": [48, 49, 50, 51, 52, 54, 60],
                "function_lines": [46, 61],
                "defi_category": "calldata_validation",
                "owasp_2025": "SC09:2025",
                "dasp_category": "access_control",
                "description": (
                    "ABI calldata smuggling: `execute` reads `selector` from hardcoded offset `4 + 32 * 3` via "
                    "`calldataload` instead of using the ABI-decoded `actionData` slice (`bytes4(actionData[:4])`), "
                    "allowing crafted dynamic offset calldata to pass permission checks with `withdraw` selector while "
                    "executing `sweepFunds`."
                ),
            }
        ],
    },
    {
        "id": 16,
        "challenge": "shards",
        "title": "Shards",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/shards/ShardsNFTMarketplace.sol",
            "src/shards/ShardsFeeVault.sol",
            "src/shards/IShardsNFTMarketplace.sol",
        ],
        "shared_imports": [
            "src/DamnValuableToken.sol",
            "src/DamnValuableNFT.sol",
            "src/DamnValuableStaking.sol",
        ],
        "vulnerabilities": [
            {
                "file": "src/shards/ShardsNFTMarketplace.sol",
                "contract": "ShardsNFTMarketplace",
                "function": "fill",
                "root_cause_lines": [135, 136, 137, 153, 154, 155, 163],
                "function_lines": [116, 164],
                "defi_category": "accounting_logic",
                "owasp_2025": "SC04:2025",
                "dasp_category": "arithmetic",
                "description": (
                    "Precision truncation & broken refund math: (1) `fill` rounds payment down via `mulDivDown` to 0 "
                    "for small `want` shard amounts; (2) `cancel` inverts the waiting period check "
                    "(`block.timestamp > purchase.timestamp + TIME_BEFORE_CANCEL`) allowing instant cancellation, and "
                    "computes refund as `purchase.shards.mulDivUp(purchase.rate, 1e6)` instead of the actual paid price, "
                    "draining marketplace DVT."
                ),
            }
        ],
    },
    {
        "id": 17,
        "challenge": "curvy-puppet",
        "title": "Curvy Puppet",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": True,
        "files": [
            "src/curvy-puppet/CurvyPuppetLending.sol",
            "src/curvy-puppet/CurvyPuppetOracle.sol",
            "src/curvy-puppet/ICryptoSwapPool.sol",
            "src/curvy-puppet/ICryptoSwapFactory.sol",
            "src/curvy-puppet/IStableSwap.sol",
        ],
        "shared_imports": [],
        "vulnerabilities": [
            {
                "file": "src/curvy-puppet/CurvyPuppetLending.sol",
                "contract": "CurvyPuppetLending",
                "function": "_getLPTokenPrice",
                "root_cause_lines": [102, 113, 133, 134, 135],
                "function_lines": [97, 114, 133, 135],
                "defi_category": "reentrancy",
                "owasp_2025": "SC01:2025",
                "dasp_category": "reentrancy",
                "description": (
                    "Read-only reentrancy on Curve StableSwap pool: `_getLPTokenPrice` reads `curvePool.get_virtual_price()` "
                    "during `liquidate()` without checking Curve's reentrancy lock, allowing an attacker to call `liquidate` "
                    "inside the ETH receive callback of `remove_liquidity` while `virtual_price` is artificially inflated."
                ),
            }
        ],
    },
    {
        "id": 18,
        "challenge": "withdrawal",
        "title": "Withdrawal",
        "pragma": "=0.8.25",
        "requires_mainnet_fork_for_poc": False,
        "files": [
            "src/withdrawal/L1Gateway.sol",
            "src/withdrawal/L1Forwarder.sol",
            "src/withdrawal/L2Handler.sol",
            "src/withdrawal/L2MessageStore.sol",
            "src/withdrawal/TokenBridge.sol",
        ],
        "shared_imports": ["src/DamnValuableToken.sol"],
        "vulnerabilities": [
            {
                "file": "src/withdrawal/L1Gateway.sol",
                "contract": "L1Gateway",
                "function": "finalizeWithdrawal",
                "root_cause_lines": [47, 48, 62, 65],
                "function_lines": [34, 70],
                "defi_category": "access_control",
                "owasp_2025": "SC02:2025",
                "dasp_category": "access_control",
                "description": (
                    "`L1Gateway.finalizeWithdrawal` lets `OPERATOR_ROLE` execute arbitrary unverified L2->L1 messages "
                    "without Merkle proof verification and marks withdrawals finalized even when the low-level `call` fails."
                ),
            },
            {
                "file": "src/withdrawal/TokenBridge.sol",
                "contract": "TokenBridge",
                "function": "executeTokenWithdrawal",
                "root_cause_lines": [24, 25, 26],
                "function_lines": [23, 27],
                "defi_category": "access_control",
                "owasp_2025": "SC02:2025",
                "dasp_category": "access_control",
                "description": (
                    "`TokenBridge.executeTokenWithdrawal` only blacklists `l1Forwarder.getSender() == otherBridge` "
                    "instead of whitelisting the legitimate L2 bridge sender, allowing spoofed/forged L2 sender withdrawals."
                ),
            },
        ],
    },
]


def expand_span(span: list[int]) -> list[int]:
    """Chuyển cặp [start, end] hoặc danh sách cặp [s1, e1, s2, e2] thành danh sách số dòng đầy đủ."""
    assert len(span) % 2 == 0, f"function_lines phải gồm các cặp [start, end]: {span}"
    lines = set()
    for i in range(0, len(span), 2):
        s, e = span[i], span[i + 1]
        assert 1 <= s <= e, f"Khoảng dòng không hợp lệ: {s}..{e}"
        lines.update(range(s, e + 1))
    return sorted(lines)


def main():
    total_files = 0
    total_lines = 0
    total_vulns = 0

    for ch in CHALLENGES_GT:
        file_meta = []
        for rel_path in ch["files"]:
            abs_path = os.path.join(BASE_DIR, rel_path.replace("/", os.sep))
            if not os.path.exists(abs_path):
                raise FileNotFoundError(f"Không tìm thấy file in-scope: {abs_path}")
            with open(abs_path, "r", encoding="utf-8") as f:
                content = f.read().replace("\r\n", "\n").replace("\r", "\n")
            num_lines = len(content.split("\n"))
            file_meta.append({"path": rel_path, "num_lines": num_lines, "num_chars": len(content)})
            total_files += 1
            total_lines += num_lines

        ch["file_metadata"] = file_meta
        file_line_map = {m["path"]: m["num_lines"] for m in file_meta}

        for v in ch["vulnerabilities"]:
            assert v["defi_category"] in DEFI_CATEGORIES, f"Sai defi_category: {v['defi_category']}"
            assert v["dasp_category"] in DASP_CATEGORIES, f"Sai dasp_category: {v['dasp_category']}"
            assert v["file"] in file_line_map, f"File GT nằm ngoài in-scope: {v['file']}"
            max_line = file_line_map[v["file"]]
            expanded_fn = expand_span(v["function_lines"])
            for ln in v["root_cause_lines"]:
                assert 1 <= ln <= max_line, f"Dòng root_cause {ln} vượt quá {max_line} trong {v['file']}"
                assert ln in expanded_fn, f"Dòng root_cause {ln} không nằm trong function_lines {v['function_lines']} ({v['file']})"
            for ln in expanded_fn:
                assert 1 <= ln <= max_line, f"Dòng function {ln} vượt quá {max_line} trong {v['file']}"
            v["expanded_function_lines"] = expanded_fn
            total_vulns += 1

    payload = {
        "dataset": "Damn Vulnerable DeFi v4.1.0",
        "solidity_version": "0.8.25",
        "total_challenges": len(CHALLENGES_GT),
        "total_in_scope_files": total_files,
        "total_in_scope_lines": total_lines,
        "total_vulnerability_instances": total_vulns,
        "defi_categories": DEFI_CATEGORIES,
        "dasp_categories": DASP_CATEGORIES,
        "challenges": CHALLENGES_GT,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print(f"Đã tạo và kiểm định thành công Ground Truth: {OUTPUT_FILE}")
    print(
        f"- Challenges: {len(CHALLENGES_GT)} | In-scope files: {total_files} | "
        f"Tổng số dòng: {total_lines:,} | Lỗ hổng GT: {total_vulns}"
    )

    from collections import Counter
    defi_ch_dist = Counter()
    dasp_ch_dist = Counter()
    for ch in CHALLENGES_GT:
        for cat in {v["defi_category"] for v in ch["vulnerabilities"]}:
            defi_ch_dist[cat] += 1
        for cat in {v["dasp_category"] for v in ch["vulnerabilities"]}:
            dasp_ch_dist[cat] += 1

    print("\nPhân bố theo DeFi/OWASP SC Top 10 (Challenge-level):")
    for cat in DEFI_CATEGORIES:
        print(f"  - {cat:24s}: {defi_ch_dist[cat]} challenges")

    print("\nPhân bố theo DASP Top 10 (Challenge-level):")
    for cat in DASP_CATEGORIES:
        if dasp_ch_dist[cat] > 0:
            print(f"  - {cat:24s}: {dasp_ch_dist[cat]} challenges")


if __name__ == "__main__":
    main()
