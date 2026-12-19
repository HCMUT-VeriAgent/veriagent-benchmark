

pragma solidity =0.8.25;

import {Initializable} from "solady/utils/Initializable.sol";
import {Ownable} from "solady/auth/Ownable.sol";
import {ProtocolStaking, ProtocolToken} from "./shared_03.sol";





contract MarketFeeVault is Initializable, Ownable {
    ProtocolToken public token;
    ProtocolStaking public staking;

    constructor() {
        _initializeOwner(address(0xdeadbeef));
        _disableInitializers();
    }

    function initialize(address _owner, ProtocolToken _token) external initializer {
        _initializeOwner(_owner);
        token = _token;
    }

    function deposit(uint256 amount, bool stake) external {
        token.transferFrom(msg.sender, address(this), amount);
        if (address(staking) != address(0) && stake) {
            staking.stake(amount);
        }
    }

    function withdraw(address receiver, bool unstake) external onlyOwner {
        uint256 unstakedAmount = token.balanceOf(address(this));
        uint256 rewards;
        uint256 stakedAmount;
        if (address(staking) != address(0) && unstake) {
            rewards = staking.claim();
            stakedAmount = staking.balanceOf(address(this));
            staking.withdraw(stakedAmount);
        }
        token.transfer(receiver, unstakedAmount + rewards + stakedAmount);
    }

    function enableStaking(ProtocolStaking _staking) external onlyOwner {
        staking = _staking;
        require(staking.token() == token);
        token.approve(address(_staking), type(uint256).max);
    }
}
