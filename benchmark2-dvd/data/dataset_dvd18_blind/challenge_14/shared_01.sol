

pragma solidity =0.8.25;

import {ERC20} from "solmate/tokens/ERC20.sol";

contract ProtocolToken is ERC20 {
    constructor() ERC20("ProtocolToken", "PTK", 18) {
        _mint(msg.sender, type(uint256).max);
    }
}
