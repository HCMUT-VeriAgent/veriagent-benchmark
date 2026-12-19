

pragma solidity =0.8.25;

import {CrossChainForwarder} from "./contract_02.sol";
import {OriginMessageLog} from "./contract_04.sol";





contract OriginMessageSender {
    OriginMessageLog public immutable l2MessageStore;
    uint256 public nonce;
    CrossChainForwarder public immutable l1Forwarder;

    constructor(OriginMessageLog _l2MessageStore, CrossChainForwarder _l1Forwarder) {
        l2MessageStore = _l2MessageStore;
        l1Forwarder = _l1Forwarder;
    }

    function sendMessage(address target, bytes calldata message) external {
        l2MessageStore.store({
            target: address(l1Forwarder),
            data: abi.encodeCall(CrossChainForwarder.forwardMessage, (nonce, msg.sender, target, message))
        });

        unchecked {
            nonce++;
        }
    }
}
