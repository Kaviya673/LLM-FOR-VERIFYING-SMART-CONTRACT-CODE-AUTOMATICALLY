```solidity

pragma solidity ^0.6.0;


contract BeaconRegistry {

    mapping(address => string) private beaconRegistry;


    function registerBeacon(string memory _beaconName, string memory _beaconDescription, string memory _beaconSymbol, uint256 _decimals, string memory _beaconUrl) public {

        require(bytes(beaconRegistry[msg.sender]).length == 0, "Beacon already registered.");

        beaconRegistry[msg.sender] = abi.encodePacked(_beaconName, _beaconDescription, _beaconSymbol, _decimals, _beaconUrl);

   0x0000000000000000000000000000000