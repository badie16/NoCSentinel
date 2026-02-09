library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity detector is
    port (packet_count : in unsigned(7 downto 0); alert : out std_logic);
end entity;

architecture rtl of detector is
begin
    process(all) is
    begin
        if to_integer(packet_count) <= 16 then
            alert <= '0';
        else
            alert <= '1';
        end if;
    end process;
end architecture;
