

pragma solidity =0.8.25;

import {ProtocolToken} from "./shared_01.sol";
import {CrossChainForwarder} from "./contract_02.sol";

contract AssetBridgeVault {
    ProtocolToken public immutable token;
    CrossChainForwarder public immutable l1Forwarder;
    address public immutable otherBridge;

    uint256 public totalDeposits;

    error Unauthorized();

    constructor(ProtocolToken _token, CrossChainForwarder _forwarder, address _otherBridge) {
        token = _token;
        l1Forwarder = _forwarder;
        otherBridge = _otherBridge;
    }

    function executeTokenWithdrawal(address receiver, uint256 amount) external {
        if (msg.sender != address(l1Forwarder) || l1Forwarder.getSender() == otherBridge) revert Unauthorized();
        totalDeposits -= amount;
        token.transfer(receiver, amount);
    }

    



}
