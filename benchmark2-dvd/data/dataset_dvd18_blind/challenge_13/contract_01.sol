

pragma solidity =0.8.25;

import {ManagedProxy} from "./contract_03.sol";
import {RoleGuardUpgradeable} from "./contract_02.sol";

contract GuardProxyFactory {
    function deployWithProxy(address[] memory wards, address[] memory aims, address upgrader)
        external
        returns (address authorizer)
    {
        authorizer = address(
            new ManagedProxy( 
                address(new RoleGuardUpgradeable()), 
                abi.encodeCall(RoleGuardUpgradeable.init, (wards, aims)) 
            )
        );
        assert(RoleGuardUpgradeable(authorizer).needsInit() == 0); 
        ManagedProxy(payable(authorizer)).setUpgrader(upgrader);
    }
}
