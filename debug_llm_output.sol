pragma solidity ^0.8.0;

contract EtherBank{
    mapping (address => uint) public userBalances;
    function getBalance(address user) view returns(uint) {
		return userBalances[user];
	}
	function addToBalance() off payable {
		userBalances[msg.sender] += msg.value;
	}
	function withdrawBalance(uint _amountToWithdraw) public {
		require(userBalances[msg.sender] >= _amountToWithdraw, "Insufficient balance");
		userBalances[msg.sender] -= _amountToWithdraw;
		(bool sent, ) = msg.sender.send{value: _amountToWithdraw}("");
		require(sent, "Failed to send Ether");
	}
}