-- Tabelas de lojas do Legends Idle.
-- As lojas reais (suprimentos e compra de saque) chegam com os itens da F1/F5.
-- As funções abaixo mantêm a mesma interface que o motor e os NPCs esperam.

SupplyShopConfigTable = {}
LootShopConfigTable = {}

SupplyShopConfig = {}
for _, categoryTable in pairs(SupplyShopConfigTable) do
	for _, itemTable in ipairs(categoryTable) do
		table.insert(SupplyShopConfig, itemTable)
	end
end

function FindSupplyShopItem(itemName)
	for _, item in ipairs(SupplyShopConfig) do
		if string.starts(item.itemName:lower(), itemName:lower()) then
			return item
		end
	end
end

LootShopConfig = {}
for _, items in pairs(LootShopConfigTable) do
	for _, item in ipairs(items) do
		table.insert(LootShopConfig, item)
	end
end

function FindLootShopCategory(categoryName)
	for category, items in pairs(LootShopConfigTable) do
		if string.starts(category:lower(), categoryName:lower()) then
			return items
		end
	end
end

function FindLootShopItem(itemName)
	for _, item in ipairs(LootShopConfig) do
		if string.starts(item.itemName:lower(), itemName:lower()) then
			return item
		end
	end
end
