

pragma solidity =0.8.25;

import {MedianPriceFeed} from "./contract_02.sol";

contract PriceFeedInitializer {
    event NewMedianPriceFeed(address oracleAddress);

    MedianPriceFeed public oracle;

    constructor(address[] memory sources, string[] memory symbols, uint256[] memory initialPrices) {
        oracle = new MedianPriceFeed(sources, true);
        oracle.setupInitialPrices(sources, symbols, initialPrices);
        emit NewMedianPriceFeed(address(oracle));
    }
}
