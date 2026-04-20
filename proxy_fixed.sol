pragma solidity ^0.8.0;

contract Proxy {
    address owner;

    constructor() public {
        owner = msg.sender;
    }

    function forward(address callee, bytes memory _data) external {
        require(callee.delegatecall(_data), "Delegatecall failed");
    }
}