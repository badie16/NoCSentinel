library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;
use std.textio.all;

entity detector_tb is
end entity;

architecture simulation of detector_tb is
    signal packet_count : unsigned(7 downto 0) := (others => '0');
    signal alert : std_logic;
begin
    dut: entity work.detector port map (packet_count, alert);
    process
        file vectors : text open read_mode is "test_vectors.csv";
        variable row_data : line;
        variable count, expected, checked : integer := 0;
        variable delimiter : character;
    begin
        while not endfile(vectors) loop
            readline(vectors, row_data);
            read(row_data, count);
            read(row_data, delimiter);
            read(row_data, expected);
            assert delimiter = ',' and count = checked severity failure;
            packet_count <= to_unsigned(count, packet_count'length);
            wait for 1 ns;
            assert (expected = 1 and alert = '1') or (expected = 0 and alert = '0')
                report "Mismatch at count " & integer'image(count) severity failure;
            checked := checked + 1;
        end loop;
        assert checked = 256 report "Incomplete input coverage" severity failure;
        report "Passed all 256 packet counts";
        wait;
    end process;
end architecture;
