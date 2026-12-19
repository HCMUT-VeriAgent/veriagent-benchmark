

pragma solidity =0.8.25;

import {ERC1155} from "@openzeppelin/contracts/token/ERC1155/ERC1155.sol";
import {IERC721Receiver} from "@openzeppelin/contracts/token/ERC721/IERC721Receiver.sol";
import {Clones} from "@openzeppelin/contracts/proxy/Clones.sol";
import {IFractionalNFTMarket} from "./contract_03.sol";
import {MarketFeeVault} from "./contract_02.sol";
import {ProtocolToken} from "./shared_01.sol";
import {ProtocolNFT} from "./shared_02.sol";
import {FixedPointMathLib} from "solmate/utils/FixedPointMathLib.sol";






contract FractionalNFTMarket is IFractionalNFTMarket, IERC721Receiver, ERC1155 {
    using FixedPointMathLib for uint256;

    
    uint32 public constant TIME_BEFORE_CANCEL = 1 days;

    
    uint32 public constant CANCEL_PERIOD_LENGTH = 2 days;

    ProtocolNFT public immutable nft;
    ProtocolToken public immutable paymentToken;
    MarketFeeVault public immutable feeVault;
    address public immutable oracle;

    uint64 public offerCount;
    uint256 public feesInBalance;
    uint256 public rate; 
    mapping(uint64 offerId => Offer) public offers;
    mapping(uint256 nftId => uint64 offerId) public nftToOffers;
    mapping(uint64 offerdId => Purchase[]) public purchases;

    constructor(
        ProtocolNFT _nft,
        ProtocolToken _paymentToken,
        address _feeVaultImplementation,
        address _oracle,
        uint256 _initialRate
    ) ERC1155("") {
        paymentToken = _paymentToken;
        nft = _nft;
        oracle = _oracle;
        rate = _initialRate;

        
        feeVault = MarketFeeVault(Clones.clone(_feeVaultImplementation));
        feeVault.initialize(msg.sender, _paymentToken);
        paymentToken.approve(address(feeVault), type(uint256).max);
    }

    






    function openOffer(uint256 nftId, uint256 totalShards, uint256 price) external returns (uint256) {
        if (price == 0) revert BadPrice();
        offerCount++; 

        
        offers[offerCount] = Offer({
            nftId: nftId,
            totalShards: totalShards,
            stock: totalShards,
            price: price,
            seller: msg.sender,
            isOpen: true
        });

        nftToOffers[nftId] = offerCount;

        emit NewOffer(offerCount, msg.sender, nftId, totalShards, price);

        _chargeFees(price);

        
        nft.safeTransferFrom(msg.sender, address(this), nftId, "");

        return offerCount;
    }

    



    function redeem(uint256 nftId) external {
        if (nft.ownerOf(nftId) != address(this)) revert UnknownNFT(nftId);
        uint64 offerId = nftToOffers[nftId];
        Offer memory offer = offers[offerId];
        if (offer.isOpen) revert StillOpen();

        delete offers[offerId];
        _burn(msg.sender, nftId, offer.totalShards);

        nft.safeTransferFrom(address(this), msg.sender, nftId, "");
    }

    function depositFees(bool stake) external {
        feeVault.deposit(feesInBalance, stake);
        feesInBalance = 0;
    }

    



    function fill(uint64 offerId, uint256 want) external returns (uint256 purchaseIndex) {
        Offer storage offer = offers[offerId];
        if (want == 0) revert BadAmount();
        if (offer.price == 0) revert UnknownOffer();
        if (want > offer.stock) revert OutOfStock();
        if (!offer.isOpen) revert NotOpened(offerId);

        offer.stock -= want;
        purchaseIndex = purchases[offerId].length;
        uint256 _currentRate = rate;
        purchases[offerId].push(
            Purchase({
                shards: want,
                rate: _currentRate,
                buyer: msg.sender,
                timestamp: uint64(block.timestamp),
                cancelled: false
            })
        );
        paymentToken.transferFrom(
            msg.sender, address(this), want.mulDivDown(_toPTK(offer.price, _currentRate), offer.totalShards)
        );
        if (offer.stock == 0) _closeOffer(offerId);
    }

    


    function cancel(uint64 offerId, uint256 purchaseIndex) external {
        Offer storage offer = offers[offerId];
        Purchase storage purchase = purchases[offerId][purchaseIndex];
        address buyer = purchase.buyer;

        if (msg.sender != buyer) revert NotAllowed();
        if (!offer.isOpen) revert NotOpened(offerId);
        if (purchase.cancelled) revert AlreadyCancelled();
        if (
            purchase.timestamp + CANCEL_PERIOD_LENGTH < block.timestamp
                || block.timestamp > purchase.timestamp + TIME_BEFORE_CANCEL
        ) revert BadTime();

        offer.stock += purchase.shards;
        assert(offer.stock <= offer.totalShards); 
        purchase.cancelled = true;

        emit Cancelled(offerId, purchaseIndex);

        paymentToken.transfer(buyer, purchase.shards.mulDivUp(purchase.rate, 1e6));
    }

    


    function setRate(uint256 newRate) external {
        if (msg.sender != oracle) revert NotAllowed();
        if (newRate == 0 || rate == newRate) revert BadRate();
        rate = newRate;
    }

    



    function getFee(uint256 price, uint256 _rate) public pure returns (uint256) {
        uint256 fee = price.mulDivDown(1e6, 100e6); 
        return _toPTK(fee, _rate);
    }

    function getOffer(uint64 offerId) external view returns (Offer memory) {
        return offers[offerId];
    }

    function onERC721Received(address, address, uint256, bytes calldata) external pure returns (bytes4) {
        return IERC721Receiver.onERC721Received.selector;
    }

    function _chargeFees(uint256 price) private {
        uint256 feeAmount = getFee(price, rate);
        feesInBalance += feeAmount;
        emit Fee(feeAmount);
        paymentToken.transferFrom(msg.sender, address(this), feeAmount);
        assert(feesInBalance <= paymentToken.balanceOf(address(this))); 
    }

    function _closeOffer(uint64 offerId) private {
        Offer memory offer = offers[offerId];
        Purchase[] memory _purchases = purchases[offerId];
        uint256 payment;

        for (uint256 i = 0; i < _purchases.length; i++) {
            Purchase memory purchase = _purchases[i];
            if (purchase.cancelled) continue;
            payment += purchase.shards.mulWadUp(purchase.rate);
            _mint({to: purchase.buyer, id: offer.nftId, value: purchase.shards, data: ""});
            assert(balanceOf(purchase.buyer, offer.nftId) <= offer.totalShards); 
        }

        offers[offerId].isOpen = false;
        emit ClosedOffer(offerId);
        paymentToken.transfer(offer.seller, payment);
    }

    function _toPTK(uint256 _value, uint256 _rate) private pure returns (uint256) {
        return _value.mulDivDown(_rate, 1e6);
    }
}
